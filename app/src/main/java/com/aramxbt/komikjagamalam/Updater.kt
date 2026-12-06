package com.aramxbt.komikjagamalam

import android.content.ContentProvider
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.database.Cursor
import android.database.MatrixCursor
import android.net.Uri
import android.os.Build
import android.os.ParcelFileDescriptor
import android.provider.OpenableColumns
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.zip.ZipFile

data class UpdateInfo(
    val versionCode: Int,
    val versionName: String,
    val apkUrl: String,
    val notes: String,
    val latestEpisode: String
)

/**
 * Provider kecil khusus menyajikan APK hasil unduhan dari cacheDir/updates/
 * ke pemasang paket Android. Authority: com.aramxbt.komikjagamalam.fileprovider
 */
class UpdateFileProvider : ContentProvider() {

    override fun onCreate(): Boolean = true

    private fun fileFor(uri: Uri): File? {
        val ctx = context ?: return null
        val name = uri.lastPathSegment ?: return null
        if (name.contains("/") || name.contains("\\") || name.contains("..")) return null
        val f = File(File(ctx.cacheDir, "updates"), name)
        return if (f.exists()) f else null
    }

    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        val f = fileFor(uri) ?: throw java.io.FileNotFoundException(uri.toString())
        return ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY)
    }

    override fun getType(uri: Uri): String = "application/vnd.android.package-archive"

    override fun query(
        uri: Uri,
        projection: Array<out String>?,
        selection: String?,
        selectionArgs: Array<out String>?,
        sortOrder: String?
    ): Cursor? {
        val f = fileFor(uri) ?: return null
        val cursor = MatrixCursor(arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE))
        cursor.addRow(arrayOf<Any>(f.name, f.length()))
        return cursor
    }

    override fun insert(uri: Uri, values: ContentValues?): Uri? = null
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int = 0
    override fun update(
        uri: Uri,
        values: ContentValues?,
        selection: String?,
        selectionArgs: Array<out String>?
    ): Int = 0
}

object Updater {
    const val UPDATE_JSON_URL =
        "https://raw.githubusercontent.com/Ahmadramdani09/komik-jaga-malam/main/update.json"
    private const val APK_NAME = "komik-update.apk"
    const val PROVIDER_AUTHORITY = "com.aramxbt.komikjagamalam.fileprovider"

    fun installedVersionCode(ctx: Context): Int {
        val pi = ctx.packageManager.getPackageInfo(ctx.packageName, 0)
        return if (Build.VERSION.SDK_INT >= 28) {
            pi.longVersionCode.toInt()
        } else {
            @Suppress("DEPRECATION") pi.versionCode
        }
    }

    /** Ambil update.json. Null bila offline / error apa pun (gagal diam-diam). */
    fun fetchInfo(): UpdateInfo? {
        return try {
            val conn = URL(UPDATE_JSON_URL).openConnection() as HttpURLConnection
            conn.connectTimeout = 6000
            conn.readTimeout = 6000
            conn.instanceFollowRedirects = true
            conn.setRequestProperty("Cache-Control", "no-cache")
            if (conn.responseCode != HttpURLConnection.HTTP_OK) return null
            val text = conn.inputStream.bufferedReader().use { it.readText() }
            val j = JSONObject(text)
            UpdateInfo(
                versionCode = j.getInt("versionCode"),
                versionName = j.optString("versionName"),
                apkUrl = j.getString("apkUrl"),
                notes = j.optString("notes"),
                latestEpisode = j.optString("latestEpisode")
            )
        } catch (e: Exception) {
            null
        }
    }

    /** Unduh APK ke cacheDir/updates/. Null bila gagal / berkas tidak valid. */
    fun download(ctx: Context, info: UpdateInfo, onProgress: (Int) -> Unit): File? {
        return try {
            val dir = File(ctx.cacheDir, "updates").apply { mkdirs() }
            val out = File(dir, APK_NAME)
            val conn = URL(info.apkUrl).openConnection() as HttpURLConnection
            conn.connectTimeout = 10000
            conn.readTimeout = 20000
            conn.instanceFollowRedirects = true
            if (conn.responseCode != HttpURLConnection.HTTP_OK) return null
            val total = conn.contentLengthLong
            conn.inputStream.use { input ->
                FileOutputStream(out).use { fos ->
                    val buf = ByteArray(64 * 1024)
                    var done = 0L
                    var lastPct = -1
                    while (true) {
                        val read = input.read(buf)
                        if (read < 0) break
                        if (read == 0) continue
                        fos.write(buf, 0, read)
                        done += read
                        if (total > 0) {
                            val pct = (done * 100 / total).toInt()
                            if (pct != lastPct) {
                                lastPct = pct
                                onProgress(pct)
                            }
                        }
                    }
                }
            }
            // Verifikasi: cukup besar dan benar-benar APK (zip berisi AndroidManifest.xml)
            if (out.length() < 1_000_000) return null
            ZipFile(out).use { z ->
                if (z.getEntry("AndroidManifest.xml") == null) return null
            }
            out
        } catch (e: Exception) {
            null
        }
    }

    fun installIntent(apk: File): Intent {
        val uri = Uri.Builder()
            .scheme("content")
            .authority(PROVIDER_AUTHORITY)
            .appendPath(apk.name)
            .build()
        return Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "application/vnd.android.package-archive")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
    }
}
