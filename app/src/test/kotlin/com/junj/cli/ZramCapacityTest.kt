package com.junj.cli

import com.junj.device.swap.zramMiBToBytes
import kotlin.test.*

class ZramCapacityTest {
    @Test fun `capacities use MiB and support values above Int bytes`() {
        for (type in listOf("1", "2")) {
            val config = parseArgs(arrayOf("-t", type, "-a", "6", "-d", "4096", "-z", "1024"))
            assertEquals(4096L, config.zramDisksizeMiB)
            assertEquals(1024L, config.zramMemLimitMiB)
            assertEquals(4294967296L, zramMiBToBytes(config.zramDisksizeMiB!!))
            assertTrue(config.timestamp.endsWith("_d4096_z1024"))
        }
    }
    @Test fun `defaults and long options`() {
        val defaults = parseArgs(arrayOf("-t", "1", "-a", "6"))
        assertNull(defaults.zramDisksizeMiB)
        assertEquals(0L, defaults.zramMemLimitMiB)
        val explicit = parseArgs(arrayOf("-t", "2", "-a", "6", "--zram-disksize", "4096", "--zram-mem-limit", "0"))
        assertEquals(4096L, explicit.zramDisksizeMiB)
        assertEquals(0L, explicit.zramMemLimitMiB)
    }
    @Test fun `reject invalid capacities and strategies`() {
        for ((flag, value) in listOf("-d" to "0", "-d" to "-1", "-z" to "-1",
            "-d" to Long.MAX_VALUE.toString(), "-z" to Long.MAX_VALUE.toString())) {
            assertFailsWith<IllegalArgumentException> {
                parseArgs(arrayOf("-t", "1", "-a", "6", flag, value))
            }
        }
        for (type in listOf("0", "3", "4", "5")) for (flag in listOf("-d", "-z")) {
            assertFailsWith<IllegalArgumentException> {
                parseArgs(arrayOf("-t", type, "-a", "6", flag, "1024"))
            }
        }
        assertFailsWith<IllegalArgumentException> { zramMiBToBytes(Long.MAX_VALUE) }
    }
}
