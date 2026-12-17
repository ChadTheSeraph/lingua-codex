/* ==========================================================================
   Cantus Codex — Gemini Interactions API & Lyria 3.5 Studio Bridge
   Uses v1beta /interactions with x-goog-api-key (no deprecated models)
   ========================================================================== */
(function (root) {
  "use strict";

  const Suite = (root.CantusSuite = root.CantusSuite || {});
  const INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions";

  function base64ToBlob(b64, mimeType) {
    const binStr = atob(b64);
    const len = binStr.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) bytes[i] = binStr.charCodeAt(i);
    return new Blob([bytes], { type: mimeType || "application/octet-stream" });
  }

  function extractInteractionOutputs(json) {
    let text = "";
    let audio = null;

    const steps = Array.isArray(json && json.steps) ? json.steps : [];
    steps.forEach((step) => {
      if (step.type === "model_output" && Array.isArray(step.content)) {
        step.content.forEach((item) => {
          if (item.type === "text" && item.text) {
            text += (text ? "\n" : "") + item.text;
          } else if (item.type === "audio" && item.data) {
            audio = { data: item.data, mimeType: item.mime_type || "audio/mpeg" };
          }
        });
      }
    });

    if (!text && json && json.output_text) text = json.output_text;
    if (!audio && json && json.output_audio) {
      audio = {
        data: json.output_audio.data,
        mimeType: json.output_audio.mime_type || "audio/mpeg"
      };
    }
    return { text, audio, raw: json };
  }

  async function callInteractions(apiKey, body) {
    if (!apiKey || !apiKey.trim()) {
      throw new Error("Please enter a valid Gemini API key in the AI Studio tab.");
    }
    const resp = await fetch(INTERACTIONS_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-goog-api-key": apiKey.trim()
      },
      body: JSON.stringify(body)
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      const msg = (data.error && data.error.message) || `API error (${resp.status})`;
      throw new Error(msg);
    }
    return extractInteractionOutputs(data);
  }

  async function generateAILatinLyrics(opts) {
    const input = [];
    const mediaDesc = (opts.mediaInsights || [])
      .map((m) => `${m.kind}: ${m.name} [${(m.tags || []).join(", ")}]`)
      .join("; ");

    const instruction = [
      `You are a master Classical Latin poet, philologist, and songwriter.`,
      `Compose an original Latin song based on the user's simple message/meaning.`,
      `User Message / Meaning: "${opts.prompt || "Hope rising from the night"}"`,
      mediaDesc ? `Uploaded Media Moods: ${mediaDesc}` : "",
      `Latin Register: ${opts.register || "classical"}`,
      `Pronunciation Style: ${opts.pronunciationMode || "classical"} (use hard C /k/ phonetics if classical)`,
      `Current Musical Style: ${opts.fusionSummary || "Gregorian × Synthwave"}`,
      `Return ONLY valid JSON with this exact schema:`,
      `{`,
      `  "title": "Latin Title",`,
      `  "bpm": 110,`,
      `  "key": "D",`,
      `  "sections": [`,
      `    {`,
      `      "id": "intro", "name": "Intro", "latinName": "Introitus",`,
      `      "lines": [ { "la": "...", "en": "...", "pron": "..." } ]`,
      `    }`,
      `  ]`,
      `}`,
      `Include 4 to 7 sections matching structure "${opts.structure || "full"}" with 2 poetic Latin lines per section.`
    ]
      .filter(Boolean)
      .join("\n");

    input.push({ type: "text", text: instruction });

    // Attach uploaded images if present
    (opts.mediaInsights || []).forEach((m) => {
      if (m.kind === "image" && m.base64) {
        input.push({
          type: "image",
          mime_type: m.mimeType || "image/jpeg",
          data: m.base64
        });
      }
    });

    const result = await callInteractions(opts.apiKey, {
      model: opts.model || "gemini-4-hydrogen",
      input,
      store: false
    });

    const cleaned = (result.text || "")
      .replace(/^```json\s*/i, "")
      .replace(/^```\s*/i, "")
      .replace(/```\s*$/i, "")
      .trim();

    let parsed;
    try {
      parsed = JSON.parse(cleaned);
    } catch (e) {
      const match = cleaned.match(/\{[\s\S]*\}/);
      if (!match) throw new Error("Model did not return valid JSON lyrics.");
      parsed = JSON.parse(match[0]);
    }
    return parsed;
  }

  async function generateLyriaTrack(opts) {
    const input = [{ type: "text", text: opts.promptText }];
    (opts.referenceImages || []).slice(0, 4).forEach((img) => {
      if (img && img.base64) {
        input.push({
          type: "image",
          mime_type: img.mimeType || "image/jpeg",
          data: img.base64
        });
      }
    });

    const result = await callInteractions(opts.apiKey, {
      model: opts.model || "lyria-3.5",
      input: input.length === 1 ? opts.promptText : input,
      store: false
    });

    if (!result.audio) {
      throw new Error("Lyria response did not include audio data.");
    }
    const blob = base64ToBlob(result.audio.data, result.audio.mimeType);
    return {
      audioBlob: blob,
      mimeType: result.audio.mimeType,
      outputText: result.text || ""
    };
  }

  async function generateLatinTTS(opts) {
    const ttsInput = `Speak and chant these Latin lyrics expressively with ${
      opts.style || "resonant Classical Latin pronunciation (hard C)"
    }:\n\n${opts.text}`;

    const result = await callInteractions(opts.apiKey, {
      model: opts.model || "gemini-3.8-flash-tts",
      input: ttsInput,
      generation_config: {
        speech_config: {
          voice_config: {
            prebuilt_voice_config: {
              voice_name: opts.voice || "Kore"
            }
          }
        }
      },
      store: false
    });

    if (!result.audio) {
      throw new Error("TTS response did not include audio data.");
    }
    const blob = base64ToBlob(result.audio.data, result.audio.mimeType);
    return {
      audioBlob: blob,
      mimeType: result.audio.mimeType
    };
  }

  Suite.GeminiBridge = {
    generateAILatinLyrics,
    generateLyriaTrack,
    generateLatinTTS
  };
})(window);
