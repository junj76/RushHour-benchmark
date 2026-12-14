package com.junj.device.simulator

import com.junj.device.adb.AdbExecutor
import com.junj.device.adb.CommandResult
import kotlin.test.Test
import kotlin.test.assertEquals
import java.nio.file.Paths

class TouchSimulatorTest {
    @Test
    fun `monkey uses package and agreed parameters without script files`() {
        val adb = RecordingAdb()
        val simulator = TouchSimulator(adb, Paths.get("/nonexistent/monkey-test-actions"))
        simulator.simulateMonkey("com.alibaba.aliexpresshd")
        assertEquals(listOf("monkey -p com.alibaba.aliexpresshd --throttle 200 -v 200"), adb.shellCommands)
        assertEquals(emptyList(), adb.rootCommands)
    }

    @Test
    fun `short video feed emits one swipe command per requested page`() {
        val adb = RecordingAdb()
        val simulator = TouchSimulator(adb)

        simulator.simulateShortVideoFeed(
            swipeCount = 3,
            intervalMs = 0,
            startX = 100,
            startY = 1_000,
            endX = 100,
            endY = 200,
            swipeDurationMs = 350,
        )

        assertEquals(
            listOf(
                "input swipe 100 1000 100 200 350",
                "input swipe 100 1000 100 200 350",
                "input swipe 100 1000 100 200 350",
            ),
            adb.rootCommands,
        )
    }

    @Test
    fun `app action command uses app action launcher and unified runner options`() {
        val actionsDirectory = Paths.get("/tmp/app_actions/ENapp")
        val simulator = TouchSimulator(RecordingAdb(), actionsDirectory)

        assertEquals(
            listOf(
                "bash",
                "/tmp/app_actions/wsl_run_app.sh",
                "--time",
                "10",
                "--interval",
                "0.1",
                "--app",
                "bilibili",
            ),
            simulator.buildAppActionCommand("bilibili"),
        )
    }

    private class RecordingAdb : AdbExecutor {
        val rootCommands = mutableListOf<String>()
        val shellCommands = mutableListOf<String>()

        override fun shell(command: String): CommandResult {
            shellCommands += command
            return CommandResult(0, "")
        }

        override fun rootShell(command: String): CommandResult {
            rootCommands += command
            return CommandResult(0, "")
        }
    }
}
