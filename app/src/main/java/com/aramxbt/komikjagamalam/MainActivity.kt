package com.aramxbt.komikjagamalam

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.view.View
import android.view.ViewGroup
import android.widget.AbsListView
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ListView
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import kotlin.concurrent.thread

data class Episode(val folder: String, val title: String, val panels: List<String>)

object ComicData {
    // Judul episode per folder aset. Episode baru cukup ditambah di sini + folder asetnya.
    private val titles = mapOf(
        "ep1" to ("Episode 1" to "Ketukan Pertama")
    )

    fun episodes(ctx: Context): List<Episode> {
        val am = ctx.assets
        val folders = (am.list("") ?: emptyArray())
            .filter { it.matches(Regex("ep\\d+")) }
            .sorted()
        return folders.map { f ->
            val files = (am.list(f) ?: emptyArray())
                .filter { it.endsWith(".jpg") }
                .sorted()
            val meta = titles[f]
            val title = when {
                meta != null -> "${meta.first} — ${meta.second}"
                else -> "Episode ${f.removePrefix("ep")}"
            }
            Episode(f, title, files.map { "$f/$it" })
        }
    }
}

class HomeActivity : Activity() {

    // Update yang menunggu izin pemasangan; dilanjutkan otomatis di onResume.
    private var pendingUpdate: UpdateInfo? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_home)

        // Sampul dari aset
        val cover = findViewById<ImageView>(R.id.coverImage)
        assets.open("cover.jpg").use { input ->
            cover.setImageBitmap(BitmapFactory.decodeStream(input))
        }

        // Terakhir dibaca
        val prefs = getSharedPreferences("komik", Context.MODE_PRIVATE)
        val last = prefs.getString("last_ep_title", null)
        if (last != null) {
            val tv = findViewById<TextView>(R.id.lastRead)
            tv.text = "Terakhir dibaca: $last"
            tv.visibility = View.VISIBLE
        }

        // Daftar episode dinamis dari folder aset ep*/
        val container = findViewById<LinearLayout>(R.id.episodeContainer)
        for (ep in ComicData.episodes(this)) {
            val card = layoutInflater.inflate(R.layout.item_episode, container, false)
            card.findViewById<TextView>(R.id.epTitle).text = ep.title
            card.findViewById<TextView>(R.id.epMeta).text =
                "${ep.panels.size} panel • Ketuk untuk membaca"
            card.setOnClickListener {
                val intent = Intent(this, ReaderActivity::class.java)
                intent.putExtra("folder", ep.folder)
                intent.putExtra("title", ep.title)
                startActivity(intent)
            }
            container.addView(card)
        }

        // Cek pembaruan dari dalam aplikasi (gagal diam-diam bila offline)
        checkForUpdate()
    }

    override fun onResume() {
        super.onResume()
        // Lanjutkan update yang tadi menunggu izin pemasangan dari Pengaturan.
        val info = pendingUpdate
        if (info != null && packageManager.canRequestPackageInstalls()) {
            pendingUpdate = null
            downloadAndInstall(info)
        }
    }

    private fun checkForUpdate() {
        thread {
            val info = Updater.fetchInfo() ?: return@thread
            if (info.versionCode > Updater.installedVersionCode(this)) {
                runOnUiThread { if (!isFinishing) showUpdateDialog(info) }
            }
        }
    }

    private fun showUpdateDialog(info: UpdateInfo) {
        val msg = buildString {
            append("Versi ${info.versionName} sudah tersedia.")
            if (info.notes.isNotBlank()) append("\n\n").append(info.notes)
            if (info.latestEpisode.isNotBlank()) {
                append("\n\nEpisode terbaru: ").append(info.latestEpisode)
            }
            append("\n\nAplikasi diperbarui tanpa menghapus riwayat bacaanmu.")
        }
        AlertDialog.Builder(this)
            .setTitle("Versi baru tersedia")
            .setMessage(msg)
            .setPositiveButton("Update Sekarang") { _, _ -> startUpdate(info) }
            .setNegativeButton("Nanti", null)
            .show()
    }

    private fun startUpdate(info: UpdateInfo) {
        if (!packageManager.canRequestPackageInstalls()) {
            pendingUpdate = info
            AlertDialog.Builder(this)
                .setTitle("Izin pemasangan diperlukan")
                .setMessage(
                    "Android meminta izin satu kali agar Komik Jaga Malam boleh " +
                        "memasang pembaruannya sendiri. Ketuk \"Buka Pengaturan\", " +
                        "aktifkan \"Izinkan dari sumber ini\", lalu kembali ke sini — " +
                        "unduhan akan lanjut otomatis."
                )
                .setPositiveButton("Buka Pengaturan") { _, _ ->
                    val intent = Intent(
                        Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                        Uri.parse("package:$packageName")
                    )
                    startActivity(intent)
                }
                .setNegativeButton("Nanti", null)
                .show()
            return
        }
        downloadAndInstall(info)
    }

    private fun downloadAndInstall(info: UpdateInfo) {
        val bar = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 100
            setPadding(56, 32, 56, 16)
        }
        val dlg = AlertDialog.Builder(this)
            .setTitle("Mengunduh pembaruan…")
            .setView(bar)
            .setCancelable(false)
            .create()
        dlg.show()
        thread {
            val file = Updater.download(this, info) { pct ->
                runOnUiThread { bar.progress = pct }
            }
            runOnUiThread {
                if (isFinishing) return@runOnUiThread
                dlg.dismiss()
                if (file != null) {
                    startActivity(Updater.installIntent(file))
                } else {
                    Toast.makeText(
                        this,
                        "Unduhan gagal. Periksa koneksi, lalu coba lagi nanti.",
                        Toast.LENGTH_LONG
                    ).show()
                }
            }
        }
    }
}

class ReaderActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_reader)

        val folder = intent.getStringExtra("folder") ?: "ep1"
        val titleText = intent.getStringExtra("title") ?: folder
        title = titleText

        getSharedPreferences("komik", Context.MODE_PRIVATE)
            .edit()
            .putString("last_ep", folder)
            .putString("last_ep_title", titleText)
            .apply()

        val episode = ComicData.episodes(this).firstOrNull { it.folder == folder }
        val panels = episode?.panels ?: emptyList()

        val list = findViewById<ListView>(R.id.panelList)

        val back = Button(this).apply {
            text = "← Kembali ke Beranda"
            setTextColor(Color.parseColor("#EDE8DC"))
            setBackgroundColor(Color.parseColor("#17171F"))
            setPadding(0, 48, 0, 48)
            setOnClickListener { finish() }
        }
        list.addFooterView(back)
        list.adapter = PanelAdapter(this, panels)
    }
}

class PanelAdapter(
    private val ctx: Context,
    private val panels: List<String>
) : BaseAdapter() {

    private val displayWidth: Int = ctx.resources.displayMetrics.widthPixels

    override fun getCount(): Int = panels.size
    override fun getItem(position: Int): Any = panels[position]
    override fun getItemId(position: Int): Long = position.toLong()

    private fun decode(path: String): Bitmap? {
        // Panel lebar 1080; turunkan sampel bila layar lebih sempit agar hemat memori.
        val opts = BitmapFactory.Options()
        opts.inSampleSize = if (displayWidth >= 1080) 1 else 2
        return ctx.assets.open(path).use { BitmapFactory.decodeStream(it, null, opts) }
    }

    override fun getView(position: Int, convertView: View?, parent: ViewGroup): View {
        val iv = (convertView as? ImageView) ?: ImageView(ctx).apply {
            layoutParams = AbsListView.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
            adjustViewBounds = true
            scaleType = ImageView.ScaleType.FIT_XY
            setBackgroundColor(Color.BLACK)
        }
        val old = iv.tag as? Bitmap
        val bmp = decode(panels[position])
        iv.setImageBitmap(bmp)
        iv.tag = bmp
        if (old != null && old !== bmp && !old.isRecycled) old.recycle()
        return iv
    }
}
