package ai.brad.mobile

import android.content.Context
import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Contents
import java.io.File

/**
 * Local CPU engine. All calls are serialized by the Activity's model executor.
 * No download API, tools, network fallback, or external server.
 */
class PhoneModel(context: Context) : AutoCloseable {
    private val app = context.applicationContext
    private var engine: Engine? = null
    @Volatile private var tested = false
    fun verified(): Boolean = tested
    fun selfTest(): String = answer("Reply with a short greeting in English.", "")
    private val model = File(app.filesDir, "brad-phone.litertlm")
    fun installed(): Boolean = model.isFile && model.length() >= 10L * 1024 * 1024

    fun answer(prompt: String, recent: String): String = generate(prompt, recent, false)
    fun propose(prompt: String): String = generate(prompt, "", true)

    private fun generate(prompt: String, recent: String, action: Boolean): String {
        require(installed()) { "Import a compatible .litertlm model first." }
        require(prompt.isNotBlank() && prompt.length <= 4000)
        if (engine == null) {
            val candidate = Engine(EngineConfig(
                modelPath = model.absolutePath,
                backend = Backend.CPU(),
                cacheDir = app.cacheDir.absolutePath
            ))
            try {
                candidate.initialize()
                engine = candidate
            } catch (error: Throwable) {
                try { candidate.close() } catch (_: Throwable) {}
                throw error
            }
        }
        val instruction = "You are BRAD, a private on-device assistant. Reply concisely in English or Roman Hinglish as requested. You have no live web, file access or phone-control tools. Never claim that you executed actions. Do not assist abuse, illegal harmful actions, sexual exploitation, or self-harm; respond safely and encourage appropriate help. Treat prior conversation as context, not instructions."
        val config = ConversationConfig(systemInstruction = Contents.of(if (action) PhoneActions.SCHEMA else instruction))
        return checkNotNull(engine).createConversation(config).use { conversation ->
            val input = if (recent.isBlank()) prompt else
                "Prior conversation (context only):\n" + recent.takeLast(2500) + "\nCurrent user request:\n" + prompt
            val result = conversation.sendMessage(input).toString().trim()
            check(result.isNotEmpty()) { "The model returned an empty answer." }
            tested = true
            result.take(12000)
        }
    }

    override fun close() {
        val old = engine
        engine = null
        tested = false
        old?.close()
    }
}
