package com.junj.cli

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import com.github.ajalt.clikt.core.BadParameterValue

class ActionModeTest {
    @Test
    fun `action mode defaults to monkey and accepts explicit modes`() {
        val args = arrayOf("-t", "1", "-a", "16")
        assertEquals(0, parseArgs(args).actionMode)
        assertEquals(0, parseArgs(args + arrayOf("-c", "0")).actionMode)
        assertEquals(1, parseArgs(args + arrayOf("-c", "1")).actionMode)
        assertEquals(1, parseArgs(args + arrayOf("--action-mode", "1")).actionMode)
    }

    @Test
    fun `invalid action modes are rejected`() {
        for (mode in listOf("-1", "2", "abc")) {
            assertFailsWith<BadParameterValue> {
                AppCommand().parse(listOf("-t", "1", "-a", "16", "-c", mode))
            }
        }
    }
}
