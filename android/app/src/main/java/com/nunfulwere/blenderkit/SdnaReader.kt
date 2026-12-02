package com.nunfulwere.blenderkit

import java.io.ByteArrayInputStream
import java.io.DataInputStream
import java.io.EOFException
import java.nio.ByteOrder

data class SdnaMember(val typeName: String, val rawName: String, val isPointer: Boolean)
data class SdnaStruct(val typeName: String, val members: List<SdnaMember>)
data class SdnaSchema(
    val nameCount: Int,
    val typeCount: Int,
    val structCount: Int,
    val typeLengths: List<Int>,
    val structs: List<SdnaStruct>
)

class SdnaReader(payload: ByteArray, private val order: ByteOrder) {
    private val input = DataInputStream(ByteArrayInputStream(payload))

    fun parse(): SdnaSchema {
        expect("SDNA")
        expect("NAME")
        val names = readStrings("name")
        align4()
        expect("TYPE")
        val types = readStrings("type")
        align4()
        expect("TLEN")
        val typeLengths = List(types.size) { readU16() }
        align4()
        expect("STRC")
        val structCount = readCount("struct")
        val structs = ArrayList<SdnaStruct>(structCount)
        repeat(structCount) {
            val typeIndex = readU16()
            val memberCount = readU16()
            if (typeIndex !in types.indices) error("SDNA struct type index out of range")
            if (memberCount > MAX_ITEMS) error("SDNA member count exceeds safety limit")
            val members = ArrayList<SdnaMember>(memberCount)
            repeat(memberCount) {
                val memberType = readU16()
                val memberName = readU16()
                if (memberType !in types.indices || memberName !in names.indices) {
                    error("SDNA member index out of range")
                }
                val raw = names[memberName]
                members.add(SdnaMember(types[memberType], raw, raw.trimStart().startsWith("*")))
            }
            structs.add(SdnaStruct(types[typeIndex], members))
        }
        return SdnaSchema(names.size, types.size, structCount, typeLengths, structs)
    }

    private fun expect(value: String) {
        val actual = ByteArray(4)
        input.readFully(actual)
        val text = String(actual, Charsets.US_ASCII)
        if (text != value) error("Expected SDNA $value section, found $text")
    }

    private fun readCount(label: String): Int {
        val count = readU32()
        if (count > MAX_ITEMS) error("SDNA $label count exceeds safety limit")
        return count.toInt()
    }

    private fun readStrings(label: String): List<String> {
        val count = readCount(label)
        return List(count) { readCString() }
    }

    private fun readCString(): String {
        val bytes = ArrayList<Byte>()
        while (true) {
            val value = input.read()
            if (value < 0) throw EOFException("Unexpected end of SDNA string table")
            if (value == 0) break
            if (bytes.size >= MAX_STRING_BYTES) error("SDNA string exceeds 64 KiB")
            bytes.add(value.toByte())
        }
        return String(bytes.toByteArray(), Charsets.UTF_8)
    }

    private fun readU16(): Int {
        val a = input.readUnsignedByte()
        val b = input.readUnsignedByte()
        return if (order == ByteOrder.LITTLE_ENDIAN) a or (b shl 8) else (a shl 8) or b
    }

    private fun readU32(): Long {
        val b = ByteArray(4)
        input.readFully(b)
        return if (order == ByteOrder.LITTLE_ENDIAN) {
            (b[0].toLong() and 255) or ((b[1].toLong() and 255) shl 8) or
                ((b[2].toLong() and 255) shl 16) or ((b[3].toLong() and 255) shl 24)
        } else {
            ((b[0].toLong() and 255) shl 24) or ((b[1].toLong() and 255) shl 16) or
                ((b[2].toLong() and 255) shl 8) or (b[3].toLong() and 255)
        }
    }

    private fun align4() {
        val position = payloadPosition()
        val padding = (4 - (position % 4)) % 4
        repeat(padding) { input.readUnsignedByte() }
    }

    private fun payloadPosition(): Int {
        // DataInputStream wraps a byte-array stream; available() gives remaining bytes.
        return payloadSize - input.available()
    }

    private val payloadSize = payload.size

    companion object {
        private const val MAX_ITEMS = 1_000_000L
        private const val MAX_STRING_BYTES = 65_536
    }
}
