package com.nexora.nmart

import android.content.Intent
import android.content.pm.PackageManager
import android.util.Base64
import androidx.core.content.FileProvider
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReactContextBaseJavaModule
import com.facebook.react.bridge.ReactMethod
import java.io.File
import java.io.FileOutputStream

class PdfShareModule(private val reactContext: ReactApplicationContext) :
    ReactContextBaseJavaModule(reactContext) {

    override fun getName(): String = "PdfShareModule"

    private fun isPackageInstalled(pkg: String): Boolean {
        return try {
            reactContext.packageManager.getPackageInfo(pkg, 0)
            true
        } catch (_: PackageManager.NameNotFoundException) {
            false
        } catch (_: Exception) {
            false
        }
    }

    @ReactMethod
    fun sharePdfBase64(
        base64Data: String,
        fileName: String,
        shareText: String,
        preferWhatsApp: Boolean,
        promise: Promise
    ) {
        try {
            val safeName = if (fileName.endsWith(".pdf", ignoreCase = true)) fileName else "$fileName.pdf"
            val dir = File(reactContext.cacheDir, "invoices")
            if (!dir.exists()) dir.mkdirs()
            val outFile = File(dir, safeName)

            val pdfBytes = Base64.decode(base64Data, Base64.DEFAULT)
            FileOutputStream(outFile).use { it.write(pdfBytes) }

            val uri = FileProvider.getUriForFile(
                reactContext,
                "${reactContext.packageName}.fileprovider",
                outFile
            )

            val sendIntent = Intent(Intent.ACTION_SEND).apply {
                type = "application/pdf"
                putExtra(Intent.EXTRA_STREAM, uri)
                if (shareText.isNotBlank()) {
                    putExtra(Intent.EXTRA_TEXT, shareText)
                }
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }

            if (preferWhatsApp) {
                val waPkg = when {
                    isPackageInstalled("com.whatsapp") -> "com.whatsapp"
                    isPackageInstalled("com.whatsapp.w4b") -> "com.whatsapp.w4b"
                    else -> null
                }
                if (waPkg == null) {
                    promise.reject("WHATSAPP_NOT_INSTALLED", "WhatsApp is not installed on this device.")
                    return
                }
                sendIntent.setPackage(waPkg)
                sendIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                reactContext.startActivity(sendIntent)
                promise.resolve(true)
                return
            }

            val chooser = Intent.createChooser(sendIntent, "Share Invoice PDF").apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            reactContext.startActivity(chooser)
            promise.resolve(true)
        } catch (e: Exception) {
            promise.reject("PDF_SHARE_ERROR", e.message ?: "Unable to share PDF.")
        }
    }
}
