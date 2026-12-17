/* ==========================================================================
   Cantus Codex — WAV, MIDI, Lyric Sheet, .LCX & Lyria Prompt Exporters
   ========================================================================== */
(function (root) {
  "use strict";

  const Suite = (root.CantusSuite = root.CantusSuite || {});

  function triggerDownload(data, filename, mimeType) {
    const blob = data instanceof Blob ? data : new Blob([data], { type: mimeType || "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  }

  // Encode AudioBuffer to 16-bit PCM Stereo RIFF WAV
  function encodeWavFromAudioBuffer(buffer) {
    const numChannels = Math.min(2, buffer.numberOfChannels);
    const sampleRate = buffer.sampleRate;
    const numFrames = buffer.length;
    const bytesPerSample = 2;
    const blockAlign = numChannels * bytesPerSample;
    const dataSize = numFrames * blockAlign;
    const out = new ArrayBuffer(44 + dataSize);
    const view = new DataView(out);

    function writeStr(offset, str) {
      for (let i = 0; i < str.length; i++) {
        view.setUint8(offset + i, str.charCodeAt(i));
      }
    }

    writeStr(0, "RIFF");
    view.setUint32(4, 36 + dataSize, true);
    writeStr(8, "WAVE");
    writeStr(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true); // PCM
    view.setUint16(22, numChannels, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * blockAlign, true);
    view.setUint16(32, blockAlign, true);
    view.setUint16(34, 16, true);
    writeStr(36, "data");
    view.setUint32(40, dataSize, true);

    const ch0 = buffer.getChannelData(0);
    const ch1 = numChannels > 1 ? buffer.getChannelData(1) : ch0;
    let offset = 44;
    for (let i = 0; i < numFrames; i++) {
      const s0 = Math.max(-1, Math.min(1, ch0[i]));
      const s1 = Math.max(-1, Math.min(1, ch1[i]));
      view.setInt16(offset, s0 < 0 ? s0 * 0x8000 : s0 * 0x7fff, true);
      offset += 2;
      if (numChannels > 1) {
        view.setInt16(offset, s1 < 0 ? s1 * 0x8000 : s1 * 0x7fff, true);
        offset += 2;
      }
    }
    return new Blob([out], { type: "audio/wav" });
  }

  // Standard MIDI File (SMF Format 1) Encoder
  function writeVarLen(val) {
    let buffer = val & 0x7f;
    const bytes = [];
    while ((val >>= 7)) {
      buffer <<= 8;
      buffer |= (val & 0x7f) | 0x80;
    }
    while (true) {
      bytes.push(buffer & 0xff);
      if (buffer & 0x80) buffer >>= 8;
      else break;
    }
    return bytes;
  }

  function makeMidiTrackChunk(events) {
    // events: array of { tick, bytes: number[] }
    const sorted = events.slice().sort((a, b) => a.tick - b.tick);
    const body = [];
    let lastTick = 0;
    sorted.forEach((ev) => {
      const delta = Math.max(0, ev.tick - lastTick);
      lastTick = ev.tick;
      writeVarLen(delta).forEach((b) => body.push(b));
      ev.bytes.forEach((b) => body.push(b));
    });
    // End of track
    body.push(0x00, 0xff, 0x2f, 0x00);

    const chunk = new Uint8Array(8 + body.length);
    chunk[0] = 0x4d; chunk[1] = 0x54; chunk[2] = 0x72; chunk[3] = 0x6b; // MTrk
    const len = body.length;
    chunk[4] = (len >>> 24) & 0xff;
    chunk[5] = (len >>> 16) & 0xff;
    chunk[6] = (len >>> 8) & 0xff;
    chunk[7] = len & 0xff;
    chunk.set(body, 8);
    return chunk;
  }

  function exportMidiBlob(state) {
    const bp = state.blueprint;
    const song = state.song;
    const ppq = 480;
    const stepTicks = ppq / 4; // 120 ticks per 16th note
    const totalBars = (song && song.totalBars) || 4;
    const totalSteps = totalBars * 16;

    // Track 0: Tempo
    const usPerBeat = Math.round(60000000 / (bp.bpm || 110));
    const tempoTrack = makeMidiTrackChunk([
      {
        tick: 0,
        bytes: [0xff, 0x51, 0x03, (usPerBeat >>> 16) & 0xff, (usPerBeat >>> 8) & 0xff, usPerBeat & 0xff]
      }
    ]);

    const drumEvents = [];
    const bassEvents = [{ tick: 0, bytes: [0xc0, 38] }]; // Synth Bass
    const chordEvents = [{ tick: 0, bytes: [0xc1, 48] }]; // Strings
    const leadEvents = [{ tick: 0, bytes: [0xc2, 60] }]; // French Horn / Lead
    const vocalEvents = [{ tick: 0, bytes: [0xc3, 53] }]; // Voice Oohs (Lead Vocal)
    const choirEvents = [{ tick: 0, bytes: [0xc4, 52] }]; // Choir Aahs (SATB)

    function addNote(arr, ch, tick, note, vel, durTicks) {
      const n = Math.max(0, Math.min(127, Math.round(note)));
      arr.push({ tick, bytes: [0x90 | ch, n, vel] });
      arr.push({ tick: tick + durTicks, bytes: [0x80 | ch, n, 0] });
    }

    for (let s = 0; s < totalSteps; s++) {
      const tick = s * stepTicks;
      const barIdx = Math.floor(s / 16);
      const stepInBar = s % 16;

      let activeSection = (song && song.sections && song.sections[0]) || { id: "intro", startBar: 1, bars: 4 };
      let relBar = 0;
      if (song && song.sections) {
        for (const sec of song.sections) {
          const sStart = sec.startBar - 1;
          if (barIdx >= sStart && barIdx < sStart + sec.bars) {
            activeSection = sec;
            relBar = barIdx - sStart;
            break;
          }
        }
      }

      const secChords = (bp.sectionChords && bp.sectionChords[activeSection.id]) || bp.chords;
      const secMelodies = (bp.sectionMelodies && bp.sectionMelodies[activeSection.id]) || bp.melodyBars;
      const secBasses = (bp.sectionBasses && bp.sectionBasses[activeSection.id]) || bp.bassBars;
      const barInSec = relBar % secChords.length;
      const chord = secChords[barInSec];

      if (bp.drums.kick[stepInBar]) addNote(drumEvents, 9, tick, 36, 105, 80);
      if (bp.drums.snare[stepInBar]) addNote(drumEvents, 9, tick, 38, 95, 80);
      if (bp.drums.hat[stepInBar]) addNote(drumEvents, 9, tick, 42, 75, 60);
      if (bp.drums.perc[stepInBar]) addNote(drumEvents, 9, tick, 47, 80, 70);

      const bassMidi = secBasses[barInSec][stepInBar];
      if (bassMidi) addNote(bassEvents, 0, tick, bassMidi, 95, stepTicks * 2);

      if (bp.chordPattern[stepInBar]) {
        chord.midiNotes.forEach((m) => addNote(chordEvents, 1, tick, m + 12, 78, stepTicks * 4));
      }

      const leadMidi = secMelodies[barInSec][stepInBar];
      if (leadMidi) addNote(leadEvents, 2, tick, leadMidi, 88, stepTicks * 2);

      if (stepInBar % 4 === 0) {
        const vNote = leadMidi ? leadMidi : chord.midiNotes[0] + 12;
        addNote(vocalEvents, 3, tick, vNote, 96, stepTicks * 3);
      }

      if (stepInBar === 0 || stepInBar === 8) {
        chord.midiNotes.forEach((m) => addNote(choirEvents, 4, tick, m + 12, 82, stepTicks * 7));
      }
    }

    const tracks = [
      tempoTrack,
      makeMidiTrackChunk(drumEvents),
      makeMidiTrackChunk(bassEvents),
      makeMidiTrackChunk(chordEvents),
      makeMidiTrackChunk(leadEvents),
      makeMidiTrackChunk(vocalEvents),
      makeMidiTrackChunk(choirEvents)
    ];

    const header = new Uint8Array([
      0x4d, 0x54, 0x68, 0x64, // MThd
      0x00, 0x00, 0x00, 0x06,
      0x00, 0x01, // Format 1
      0x00, tracks.length,
      (ppq >>> 8) & 0xff, ppq & 0xff
    ]);

    const totalLen = header.length + tracks.reduce((a, t) => a + t.length, 0);
    const midiBytes = new Uint8Array(totalLen);
    midiBytes.set(header, 0);
    let offset = header.length;
    tracks.forEach((t) => {
      midiBytes.set(t, offset);
      offset += t.length;
    });

    return new Blob([midiBytes], { type: "audio/midi" });
  }

  function buildLyriaPrompt(state) {
    const bp = state.blueprint;
    const song = state.song;
    const genreParts = Object.entries(bp.weights || {})
      .sort((a, b) => b[1] - a[1])
      .map(([id, w]) => {
        const g = Suite.GENRES[id];
        return g ? `${Math.round(w * 100)}% ${g.name} (${g.tags})` : id;
      })
      .join(" + ");

    const pronLabel =
      song.pronunciationMode === "ecclesiastical" ? "Ecclesiastical Latin" : "Classical Latin (hard C)";

    const lyricBlocks = (song.sections || [])
      .map((sec) => {
        const tag = `[${sec.name}]`;
        const lines = sec.lines.map((l) => l.la).join("\n");
        return `${tag}\n${lines}`;
      })
      .join("\n\n");

    return [
      `Style Fusion: ${bp.hybridName.en} — ${genreParts}.`,
      `Tempo & Key: ${bp.bpm} BPM, ${bp.key} ${bp.scaleName}.`,
      `Theme & Meaning: ${state.prompt || song.subtitle || "Epic Latin anthem"}.`,
      `Vocals: Expressive ${pronLabel} vocals and layered choir singing the exact Latin lyrics below, fused seamlessly with the instrumentation (${bp.timbres.chords}, ${bp.timbres.lead}, ${bp.timbres.bass}, ${bp.timbres.drums}).`,
      ``,
      lyricBlocks
    ].join("\n");
  }

  function exportLyricMarkdown(state) {
    const bp = state.blueprint;
    const song = state.song;
    const genreLines = Object.entries(bp.weights || {})
      .sort((a, b) => b[1] - a[1])
      .map(([id, w]) => `- **${Suite.GENRES[id] ? Suite.GENRES[id].name : id}** (*${Suite.GENRES[id] ? Suite.GENRES[id].latinName : ""}*): ${Math.round(w * 100)}%`)
      .join("\n");

    const sectionsMd = (song.sections || [])
      .map((sec) => {
        const linesMd = sec.lines
          .map(
            (l) =>
              `> **${l.la}**\n> *Meaning:* ${l.en}\n> *Pronunciation:* \`${l.pron}\` | *Chords:* ${l.chords.join(" -> ")}`
          )
          .join("\n\n");
        return `### ${sec.name} (*${sec.latinName}*, Bars ${sec.startBar}–${sec.startBar + sec.bars - 1})\n\n${linesMd}`;
      })
      .join("\n\n");

    return [
      `# ❦ ${song.title}`,
      ``,
      `**Hybrid Genre:** ${bp.hybridName.en} (*${bp.hybridName.la}*)`,
      `**Tempo & Mode:** ${bp.bpm} BPM | ${bp.key} ${bp.scaleName}`,
      `**Register:** ${song.register} | **Pronunciation:** ${song.pronunciationMode}`,
      `**Prompt / Meaning:** ${state.prompt || song.subtitle}`,
      ``,
      `## Genre Fusion Recipe`,
      genreLines,
      ``,
      `## Latin Lyrics & Translation`,
      sectionsMd,
      ``,
      `## Lyria 3.5 AI Music Prompt Blueprint`,
      "```text",
      buildLyriaPrompt(state),
      "```"
    ].join("\n");
  }

  Suite.triggerDownload = triggerDownload;
  Suite.encodeWavFromAudioBuffer = encodeWavFromAudioBuffer;
  Suite.exportMidiBlob = exportMidiBlob;
  Suite.buildLyriaPrompt = buildLyriaPrompt;
  Suite.exportLyricMarkdown = exportLyricMarkdown;
})(window);
