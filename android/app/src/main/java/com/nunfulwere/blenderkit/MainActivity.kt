package com.nunfulwere.blenderkit

import android.app.Activity
import android.os.Bundle
import android.content.Intent
import android.net.Uri
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.io.BufferedInputStream
import java.io.DataInputStream
import java.io.EOFException
import java.util.zip.GZIPInputStream
import java.nio.ByteOrder

class MainActivity : Activity() {
    private lateinit var report: TextView
    private lateinit var scanButton: Button
    private var selected: Uri? = null
    private var selectedName = "No file selected"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 28, 24, 24)
            setBackgroundColor(0xFF111318.toInt())
        }
        val title = TextView(this).apply {
            text = "BLENDER-KIT  /  ANDROID TEST LAB"
            textSize = 19f
            setTextColor(0xFFB7E18A.toInt())
        }
        val intro = TextView(this).apply {
            text = "Native file test. Select a .blend file from Downloads or device storage. This first milestone scans the binary container without loading the entire file into memory."
            textSize = 14f
            setTextColor(0xFFD6DCE5.toInt())
            setPadding(0, 14, 0, 18)
        }
        val chooseButton = Button(this).apply {
            text = "Choose .blend file"
            setOnClickListener { openPicker() }
        }
        scanButton = Button(this).apply {
            text = "Scan selected file"
            isEnabled = false
            setOnClickListener { selected?.let { scan(it) } }
        }
        report = TextView(this).apply {
            text = "No file selected."
            textSize = 13f
            setTextColor(0xFFE9EDF3.toInt())
            setPadding(0, 18, 0, 0)
            setTextIsSelectable(true)
        }
        root.addView(title)
        root.addView(intro)
        root.addView(chooseButton)
        root.addView(scanButton)
        root.addView(report, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ))
        setContentView(ScrollView(this).apply { addView(root) })
    }

    private fun openPicker() {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
        }
        startActivityForResult(intent, PICK_FILE)
    }

    @Deprecated("Deprecated by platform API; retained for broad device compatibility")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != PICK_FILE || resultCode != RESULT_OK) return
        val uri = data?.data ?: return
        selected = uri
        selectedName = uri.lastPathSegment ?: "Selected Blender file"
        scanButton.isEnabled = true
        report.text = "Selected: " + selectedName + "\nReady to scan. No fixed 32 MiB browser-style limit is imposed by this app."
    }

    private fun scan(uri: Uri) {
        scanButton.isEnabled = false
        report.text = "Scanning file…"
        Thread {
            val result = runCatching {
                contentResolver.openInputStream(uri)?.use { stream ->
                    scanBlend(BufferedInputStream(stream))
                } ?: error("Android could not open this document.")
            }
            runOnUiThread {
                report.text = result.fold(
                    onSuccess = { it },
                    onFailure = { "SCAN FAILED\n" + it.javaClass.simpleName + ": " + (it.message ?: "Unknown error") }
                )
                scanButton.isEnabled = true
            }
        }.start()
    }

    private fun scanBlend(input: BufferedInputStream): String {
        input.mark(2)
        val first = input.read()
        val second = input.read()
        input.reset()
        val decodedStream = if (first == 0x1f && second == 0x8b) GZIPInputStream(input) else input
        val data = DataInputStream(decodedStream)
        val header = ByteArray(12)
        data.readFully(header)
        if (!header.copyOfRange(0, 7).contentEquals("BLENDER".toByteArray(Charsets.US_ASCII))) {
            error("Not a Blender .blend file: missing BLENDER signature.")
        }
        val pointerSize = when (header[7].toInt().toChar()) {
            '_' -> 4
            '-' -> 8
            else -> error("Unknown Blender pointer-size marker.")
        }
        val byteOrder = when (header[8].toInt().toChar()) {
            'v' -> ByteOrder.LITTLE_ENDIAN
            'V' -> ByteOrder.BIG_ENDIAN
            else -> error("Unknown Blender byte-order marker.")
        }
        val version = String(header, 9, 3, Charsets.US_ASCII)
        var blocks = 0L
        var payloadBytes = 0L
        var dnaBytes = -1L
        var sdnaSchema: SdnaSchema? = null
        val preview = ArrayList<String>()
        while (true) {
            val codeBytes = ByteArray(4)
            try { data.readFully(codeBytes) } catch (_: EOFException) {
                error("Unexpected end of file before ENDB block.")
            }
            val code = String(codeBytes, Charsets.US_ASCII)
            val length = readUInt(data, byteOrder)
            if (pointerSize == 4) readUInt(data, byteOrder) else readULong(data, byteOrder)
            readUInt(data, byteOrder)
            readUInt(data, byteOrder)
            blocks++
            payloadBytes += length
            if (code == "DNA1") {
                if (dnaBytes >= 0) error("Multiple DNA1 schema blocks found.")
                dnaBytes = length
            }
            if (preview.size < 120) preview.add(code + "    " + length + " bytes")
            if (length > Int.MAX_VALUE.toLong() * 16L) error("Implausible block length: " + length)
            if (code == "DNA1") {
                if (length > MAX_DNA_BYTES) error("DNA1 schema block exceeds the 64 MiB safety limit.")
                val dnaPayload = ByteArray(length.toInt())
                data.readFully(dnaPayload)
                sdnaSchema = SdnaReader(dnaPayload, byteOrder).parse()
            } else {
                skipFully(data, length)
            }
            if (code == "ENDB") break
            if (blocks > 2_000_000L) error("Block-count safety limit reached.")
        }
        return buildString {
            appendLine("CONTAINER SCAN COMPLETE")
            appendLine("Compression: " + if (first == 0x1f && second == 0x8b) "gzip" else "none detected")
            appendLine("File: " + selectedName)
            appendLine("Blender version marker: " + version)
            appendLine("Pointer width: " + (pointerSize * 8) + "-bit")
            appendLine("Byte order: " + if (byteOrder == ByteOrder.LITTLE_ENDIAN) "Little-endian" else "Big-endian")
            appendLine("Blocks scanned: " + blocks)
            appendLine("Total block payload bytes: " + payloadBytes)
            appendLine("Embedded SDNA (DNA1): " + if (dnaBytes >= 0) dnaBytes.toString() + " bytes" else "not found")
            if (sdnaSchema != null) {
                appendLine("SDNA names: " + sdnaSchema.nameCount)
                appendLine("SDNA types: " + sdnaSchema.typeCount)
                appendLine("SDNA structs: " + sdnaSchema.structCount)
                appendLine()
                appendLine("FIRST 40 SDNA STRUCTURES")
                sdnaSchema.structs.take(40).forEach { struct ->
                    appendLine(struct.typeName + "  (" + struct.members.size + " members)")
                }
                val inspectNames = setOf("Object", "Mesh", "Scene", "Material", "Image",
                    "Curve", "Camera", "Light", "Key", "bArmature", "bAction", "FCurve",
                    "MVert", "MPoly", "MLoop")
                val important = sdnaSchema.structs.filter { it.typeName in inspectNames }
                if (important.isNotEmpty()) {
                    appendLine()
                    appendLine("IMPORTANT STRUCTURE FIELDS")
                    important.forEach { struct ->
                        appendLine(struct.typeName + ":")
                        struct.members.take(32).forEach { member ->
                            appendLine("  " + member.typeName + " " +
                                (if (member.isPointer) "*" else "") + member.rawName)
                        }
                    }
                }
            }
            appendLine()
            appendLine("FIRST " + preview.size + " BLOCKS")
            preview.forEach { appendLine(it) }
            appendLine()
            append("SDNA schema decoding is now included. Datablock decoding, geometry/material/animation import, and GPU preview remain future milestones.")
        }
    }

    private fun readUInt(input: DataInputStream, order: ByteOrder): Long {
        val b = ByteArray(4)
        input.readFully(b)
        return if (order == ByteOrder.LITTLE_ENDIAN)
            (b[0].toLong() and 255) or ((b[1].toLong() and 255) shl 8) or
                ((b[2].toLong() and 255) shl 16) or ((b[3].toLong() and 255) shl 24)
        else ((b[0].toLong() and 255) shl 24) or ((b[1].toLong() and 255) shl 16) or
            ((b[2].toLong() and 255) shl 8) or (b[3].toLong() and 255)
    }

    private fun readULong(input: DataInputStream, order: ByteOrder): ULong {
        val b = ByteArray(8)
        input.readFully(b)
        var value = 0uL
        if (order == ByteOrder.LITTLE_ENDIAN) {
            for (i in 7 downTo 0) value = (value shl 8) or b[i].toUByte().toULong()
        } else {
            for (i in 0..7) value = (value shl 8) or b[i].toUByte().toULong()
        }
        return value
    }

    private fun skipFully(input: DataInputStream, count: Long) {
        var remaining = count
        while (remaining > 0) {
            val skipped = input.skip(remaining)
            if (skipped > 0) remaining -= skipped
            else {
                if (input.read() == -1) throw EOFException("Unexpected end of file while skipping block payload.")
                remaining--
            }
        }
    }

    companion object { private const val PICK_FILE = 4107; private const val MAX_DNA_BYTES = 64L * 1024L * 1024L }
}
