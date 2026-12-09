package com.junj.device.lifecycle

import com.junj.device.adb.AdbExecutor
import com.junj.device.adb.CommandResult
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertTrue

class RebootDeviceTest {
    @Test
    fun `unavailable device fails before reboot or boot polling`() {
        for (status in listOf(
            "adb.exe: no devices/emulators found",
            "error: device unauthorized",
            "error: device offline",
            "error: more than one device/emulator",
        )) {
            val commands = mutableListOf<String>()
            val adb = object : AdbExecutor {
                override fun shell(command: String): CommandResult {
                    commands += command
                    return CommandResult(1, status)
                }

                override fun rootShell(command: String): CommandResult {
                    error("Must not reboot an unavailable device")
                }
            }

            val error = assertFailsWith<IllegalStateException> {
                rebootDevice(adb = adb)
            }
            assertTrue(error.message.orEmpty().contains(status))
            assertTrue(error.message.orEmpty().contains("adb.exe devices -l"))
            assertEquals(listOf("cat /proc/sys/kernel/random/boot_id"), commands)
        }
    }
}
