package com.junj.cli

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNull

class AppSelectionTest {
    @Test
    fun `diagnostic selection keeps exact seven names and round count`() {
        val names = listOf("youtube", "github", "weather", "aliexpress", "gtranslate", "wiki", "uber")
        val config = parseArgs(arrayOf("-t", "0", "-a", "7", "--rounds", "3", "--app-names", names.joinToString(",")))
        assertEquals(names, config.selectedAppNames)
        assertEquals(7, config.appCount)
        assertEquals(3, config.testRoundCount)
    }

    @Test
    fun `ordinary runs do not filter names`() {
        assertNull(parseArgs(arrayOf("-t", "0", "-a", "17")).selectedAppNames)
    }

    @Test
    fun `invalid selection is rejected before running`() {
        for (names in listOf("wiki,wiki", "wiki,unknown", "wiki")) {
            assertFailsWith<IllegalArgumentException> {
                parseArgs(arrayOf("-t", "0", "-a", "2", "--app-names", names))
            }
        }
    }
}
