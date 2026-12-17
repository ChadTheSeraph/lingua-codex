/* ==========================================================================
   Cantus Codex — Main Studio Controller & Repolished UI Wiring
   ========================================================================== */
(function (root) {
  "use strict";

  const Suite = (root.CantusSuite = root.CantusSuite || {});

  const STORAGE_KEY_PROJECT = "cantus_codex_project_v2";
  const STORAGE_KEY_API = "cantus_codex_gemini_key";

  const TIMBRE_OPTIONS = {
    drums: ["orchestral", "tympana", "electronic", "lofi_kit", "trap_808", "tribal"],
    bass: ["reese", "warm_sub", "sub_808", "analog_saw", "organ_sub", "upright"],
    chords: ["strings", "synth_pad", "organ", "lyre", "rhodes", "nylon_guitar", "harpsichord", "marimba", "guitar_dist"],
    lead: ["brass", "synth_lead", "bell", "flute", "marimba", "strings_lead"],
    vocal: ["tenor", "baritone", "soprano", "alto"],
    choir: ["cathedral", "monastic", "classic", "vocoder", "whisper"],
    atmosphere: ["strings", "cathedral", "shimmer", "vinyl_pad", "dark_drone"],
    sample: ["direct"]
  };

  const state = {
    theme: "codex-dark",
    prompt: "An ancient legion ascending through thunder and shadow into golden dawn, claiming eternal glory and peace beyond the storm",
    selectedMoods: ["triumph", "storm", "sacred", "dawn"],
    selectedEmojis: ["⚔️", "⚡", "✨", "🏛️"],
    register: "classical",
    structure: "full",
    pronunciationMode: "classical",
    voiceType: "tenor",
    liveSpeech: false,
    mediaInsights: [],
    mediaAudioBuffer: null,
    layerMediaAudio: false,

    genreWeights: { epic: 45, gregorian: 25, roman: 20, ambient: 10 },
    routing: { drums: "blended", bass: "blended", chords: "blended", lead: "blended", atmosphere: "blended" },
    morphX: 0.5,
    morphY: 0.5,

    bpmOverride: 116,
    key: "D",
    scale: "dorian",
    seed: 2026,

    blueprint: null,
    trackTimbres: null,
    song: null,

    selectedSectionId: "chorus",
    currentPlaySectionId: null,
    currentPlayLineIdx: -1,
    editingLineKey: null,

    lyricDisplay: { meaning: true, pron: true, chords: true, lcx: false },
    aiUrls: { lyria: null, tts: null },
    aiBlobs: { lyria: null, tts: null }
  };

  const engine = new Suite.AudioEngine();
  let lastTickInfo = null;
  let draggingMorph = false;
  let lastSpokenKey = null;

  function $(id) {
    return document.getElementById(id);
  }

  function showToast(msg) {
    const container = $("toastContainer");
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      setTimeout(() => el.remove(), 220);
    }, 3200);
  }

  function recomputeBlueprint(preserveUserSeq) {
    const prevDrums = preserveUserSeq && state.blueprint ? state.blueprint.drums : null;
    const prevPresence = state.blueprint && state.blueprint.fx && state.blueprint.fx.vocalPresence !== undefined
      ? state.blueprint.fx.vocalPresence
      : 0.85;

    const bp = Suite.fuseGenres(state.genreWeights, state.routing, {
      bpm: state.bpmOverride,
      key: state.key,
      scale: state.scale,
      seed: state.seed
    });
    if (prevDrums) bp.drums = prevDrums;
    bp.fx.vocalPresence = prevPresence;

    state.blueprint = bp;
    if (!state.trackTimbres) {
      state.trackTimbres = Object.assign({}, bp.timbres, { vocal: state.voiceType, sample: "direct" });
    } else {
      Object.assign(state.trackTimbres, bp.timbres, { vocal: state.voiceType });
    }
    syncTopbarControlsFromBlueprint();
    syncFxControlsFromBlueprint();
    engine.updateFX(bp.fx, bp.bpm);
  }

  function composeLyrics() {
    state.song = Suite.generateLatinSong({
      prompt: state.prompt,
      mediaInsights: state.mediaInsights,
      moods: state.selectedMoods,
      emojis: state.selectedEmojis,
      register: state.register,
      structure: state.structure,
      pronunciationMode: state.pronunciationMode,
      blueprint: state.blueprint,
      seed: state.seed
    });
    if (state.song.sections.length) {
      state.selectedSectionId = state.song.sections[Math.min(2, state.song.sections.length - 1)].id;
    }
  }

  function composeFullSong(newSeed) {
    if (newSeed) state.seed = Math.floor(Math.random() * 99999) + 1;
    recomputeBlueprint(false);
    composeLyrics();
    renderAll();
    saveProjectLocal();
  }

  function initSelects() {
    const keySel = $("keySelect");
    keySel.innerHTML = Suite.NOTE_NAMES.map((n) => `<option value="${n}">${n}</option>`).join("");
    keySel.value = state.key;

    const scaleSel = $("scaleSelect");
    scaleSel.innerHTML = Object.entries(Suite.SCALES)
      .map(([k, v]) => `<option value="${k}">${v.name}</option>`)
      .join("");
    scaleSel.value = state.scale;

    const genreOpts = ['<option value="blended">Blended (Auto)</option>']
      .concat(Object.values(Suite.GENRES).map((g) => `<option value="${g.id}">${g.name}</option>`))
      .join("");

    ["routeDrums", "routeBass", "routeChords", "routeLead", "routeAtmosphere"].forEach((id) => {
      $(id).innerHTML = genreOpts;
    });
  }

  function syncTopbarControlsFromBlueprint() {
    const bp = state.blueprint;
    $("bpmSlider").value = bp.bpm;
    $("bpmInput").value = bp.bpm;
    $("keySelect").value = bp.key;
    $("scaleSelect").value = bp.scale;
  }

  function syncFxControlsFromBlueprint() {
    const fx = state.blueprint.fx;
    $("fxReverb").value = fx.reverb;
    $("fxDelay").value = fx.delay;
    $("fxCutoff").value = fx.cutoff;
    $("fxWarmth").value = fx.warmth;
    $("fxChoir").value = fx.choirBlend;
    $("fxVocalPresence").value = fx.vocalPresence !== undefined ? fx.vocalPresence : 0.85;

    $("fxReverbVal").textContent = Math.round(fx.reverb * 100) + "%";
    $("fxDelayVal").textContent = Math.round(fx.delay * 100) + "%";
    $("fxCutoffVal").textContent = fx.cutoff + " Hz";
    $("fxWarmthVal").textContent = Math.round(fx.warmth * 100) + "%";
    $("fxChoirVal").textContent = Math.round(fx.choirBlend * 100) + "%";
    $("fxVocalPresenceVal").textContent = Math.round((fx.vocalPresence !== undefined ? fx.vocalPresence : 0.85) * 100) + "%";
  }

  function renderAll() {
    renderMoodAndEmojiChips();
    renderMediaList();
    renderPresets();
    renderGenreGrid();
    renderFusionBanner();
    drawFusionPad();
    renderArrangementBar();
    renderSequencerGrid();
    renderChordRibbon();
    drawMelodyCanvas();
    renderMixerRack();
    renderLyricsStudio();
    updateLyriaPromptPreview();
  }

  function renderMoodAndEmojiChips() {
    $("moodChips").innerHTML = Suite.MOODS.map((m) => {
      const active = state.selectedMoods.includes(m.id) ? "active" : "";
      return `<button class="chip ${active}" data-mood="${m.id}">${m.label}</button>`;
    }).join("");

    $("emojiChips").innerHTML = Suite.EMOJIS.map((em) => {
      const active = state.selectedEmojis.includes(em) ? "active" : "";
      return `<button class="chip emoji-chip ${active}" data-emoji="${em}">${em}</button>`;
    }).join("");
  }

  function renderMediaList() {
    const list = $("mediaAnalysisList");
    if (!state.mediaInsights.length) {
      list.innerHTML = "";
      return;
    }
    list.innerHTML = state.mediaInsights
      .map((item, idx) => {
        const tagsHtml = (item.tags || []).map((t) => `<span class="badge badge-cyan">${t}</span>`).join(" ");
        if (item.kind === "image") {
          const swatches = (item.palette || []).map((c) => `<div class="swatch" style="background:${c};"></div>`).join("");
          return `
            <div class="media-analysis-card">
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <strong>${escapeHtml(item.name)}</strong>
                <button data-remove-media="${idx}" style="padding:1px 6px; font-size:10px;">Remove</button>
              </div>
              <img class="media-preview-thumb" src="${item.previewUrl}" alt="Uploaded visual mood" />
              <div class="swatch-row">${swatches}</div>
              <div class="chip-grid">${tagsHtml}</div>
            </div>
          `;
        }
        if (item.kind === "audio") {
          return `
            <div class="media-analysis-card">
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <strong>${escapeHtml(item.name)}</strong>
                <button data-remove-media="${idx}" style="padding:1px 6px; font-size:10px;">Remove</button>
              </div>
              <canvas id="audioThumbCanvas" width="240" height="44"></canvas>
              <div class="chip-grid">${tagsHtml} <span class="badge badge-gold">~${item.metrics.bpm} BPM</span></div>
              <label class="checkbox-row">
                <input type="checkbox" id="chkLayerAudio" ${state.layerMediaAudio ? "checked" : ""} />
                <span>Layer audio clip inside DAW Mixer</span>
              </label>
            </div>
          `;
        }
        return `
          <div class="media-analysis-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <strong>${escapeHtml(item.name)}</strong>
              <button data-remove-media="${idx}" style="padding:1px 6px; font-size:10px;">Remove</button>
            </div>
            <div style="font-size:10.5px; color:var(--text-secondary);">${escapeHtml(item.excerpt || "")}</div>
          </div>
        `;
      })
      .join("");

    const audioItem = state.mediaInsights.find((m) => m.kind === "audio");
    const canvas = $("audioThumbCanvas");
    if (audioItem && canvas) {
      const ctx = canvas.getContext("2d");
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "#38bdf8";
      const peaks = audioItem.peaks || [];
      const bw = canvas.width / Math.max(1, peaks.length);
      peaks.forEach((p, i) => {
        const h = Math.max(2, p * canvas.height * 0.9);
        ctx.fillRect(i * bw, (canvas.height - h) / 2, Math.max(1, bw - 1), h);
      });
    }

    const chk = $("chkLayerAudio");
    if (chk) {
      chk.addEventListener("change", (e) => {
        state.layerMediaAudio = e.target.checked;
        showToast(state.layerMediaAudio ? "Uploaded audio layered into Mixer." : "Uploaded audio unlayered.");
      });
    }
  }

  function renderPresets() {
    $("presetRow").innerHTML = Suite.FUSION_PRESETS.map(
      (p) => `
      <button class="preset-btn" data-preset="${p.id}">
        <strong>${p.name}</strong>
        <span>${p.subtitle}</span>
      </button>`
    ).join("");
  }

  function renderFusionBanner() {
    const bp = state.blueprint;
    $("fusionNameEn").textContent = bp.hybridName.en;
    $("fusionNameLa").textContent = `${bp.hybridName.la} — ${bp.bpm} BPM · ${bp.key} ${bp.scaleName}`;

    const ratioHtml = Object.entries(bp.weights || {})
      .sort((a, b) => b[1] - a[1])
      .map(([id, w]) => {
        const g = Suite.GENRES[id];
        const color = g ? g.color : "#d4af37";
        const pct = Math.max(4, Math.round(w * 100));
        return `<div class="fusion-ratio-seg" style="width:${pct}%; background:${color};" title="${g ? g.name : id}: ${pct}%"></div>`;
      })
      .join("");
    $("fusionRatioBar").innerHTML = ratioHtml;
  }

  function renderGenreGrid() {
    const norm = state.blueprint.weights;
    $("genreGrid").innerHTML = Object.values(Suite.GENRES)
      .map((g) => {
        const rawVal = state.genreWeights[g.id] || 0;
        const pct = norm[g.id] ? Math.round(norm[g.id] * 100) : 0;
        const activeClass = rawVal > 0 ? "active" : "";
        return `
          <div class="genre-card ${activeClass}" style="border-top: 2px solid ${rawVal > 0 ? g.color : "transparent"};">
            <div class="genre-card-top" data-toggle-genre="${g.id}">
              <div>
                <div class="genre-name">${g.name}</div>
                <div class="genre-latin">${g.latinName}</div>
              </div>
              <div class="genre-pct">${pct}%</div>
            </div>
            <input type="range" min="0" max="100" value="${rawVal}" data-weight-genre="${g.id}" />
            <div class="genre-meta">${g.bpm} BPM · ${g.tags}</div>
          </div>`;
      })
      .join("");
  }

  function drawFusionPad() {
    const canvas = $("fusionPad");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    ctx.strokeStyle = "rgba(148, 163, 184, 0.14)";
    ctx.lineWidth = 1;
    for (let i = 1; i < 4; i++) {
      ctx.beginPath(); ctx.moveTo((w / 4) * i, 0); ctx.lineTo((w / 4) * i, h); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, (h / 4) * i); ctx.lineTo(w, (h / 4) * i); ctx.stroke();
    }

    const activeIds = Object.entries(state.blueprint.weights)
      .sort((a, b) => b[1] - a[1])
      .map(([id]) => id);
    const corners = [
      { x: 10, y: 16, align: "left" },
      { x: w - 10, y: 16, align: "right" },
      { x: 10, y: h - 10, align: "left" },
      { x: w - 10, y: h - 10, align: "right" }
    ];
    ctx.font = "10px sans-serif";
    activeIds.slice(0, 4).forEach((id, idx) => {
      const g = Suite.GENRES[id];
      if (!g) return;
      const c = corners[idx];
      ctx.fillStyle = g.color;
      ctx.textAlign = c.align;
      ctx.fillText(g.name.split(" ")[0], c.x, c.y);
    });

    const px = state.morphX * w;
    const py = state.morphY * h;
    const grad = ctx.createRadialGradient(px, py, 2, px, py, 28);
    grad.addColorStop(0, "rgba(245, 215, 110, 0.92)");
    grad.addColorStop(1, "rgba(212, 175, 55, 0)");
    ctx.fillStyle = grad;
    ctx.beginPath(); ctx.arc(px, py, 28, 0, Math.PI * 2); ctx.fill();

    ctx.fillStyle = "#f5d76e";
    ctx.strokeStyle = "#080a0f";
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(px, py, 7, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  }

  function renderArrangementBar() {
    const sections = (state.song && state.song.sections) || [];
    $("arrangementBar").innerHTML = sections
      .map((sec) => {
        const sel = sec.id === state.selectedSectionId ? "selected" : "";
        const playing = sec.id === state.currentPlaySectionId ? "playing" : "";
        return `
          <div class="section-pill ${sel} ${playing}" data-select-section="${sec.id}">
            <div class="section-pill-name">${sec.name}</div>
            <div class="section-pill-bars">${sec.latinName} · Bars ${sec.startBar}-${sec.startBar + sec.bars - 1}</div>
          </div>`;
      })
      .join("");
  }

  function renderSequencerGrid() {
    const drums = state.blueprint.drums;
    const rows = [
      { key: "kick", label: "Kick / Timp.", cls: "row-kick" },
      { key: "snare", label: "Snare / Body", cls: "row-snare" },
      { key: "hat", label: "Hi-Hat", cls: "row-hat" },
      { key: "perc", label: "War Perc.", cls: "row-perc" }
    ];
    $("sequencerGrid").innerHTML = rows
      .map((r) => {
        const stepsHtml = drums[r.key]
          .map((on, idx) => {
            const beatCls = idx % 4 === 0 ? "beat-start" : "";
            const altCls = Math.floor(idx / 4) % 2 === 1 ? "beat-alt" : "";
            const onCls = on ? "on" : "";
            const playCls = engine.isPlaying && lastTickInfo && lastTickInfo.stepInBar === idx ? "playhead" : "";
            return `<button class="seq-step ${r.cls} ${beatCls} ${altCls} ${onCls} ${playCls}" data-seq-row="${r.key}" data-seq-step="${idx}"></button>`;
          })
          .join("");
        return `<div class="seq-row"><span class="seq-label">${r.label}</span>${stepsHtml}</div>`;
      })
      .join("");
  }

  function renderChordRibbon() {
    const chords = state.blueprint.chords;
    const activeBar = lastTickInfo ? lastTickInfo.barInCycle : -1;
    $("chordRibbon").innerHTML = chords
      .map(
        (c, idx) => `
      <div class="chord-slot ${activeBar === idx ? "active-bar" : ""}" data-audition-chord="${idx}">
        <span class="chord-symbol">${c.name}</span>
        <span class="chord-degree">${c.degree} · Bar ${idx + 1}</span>
      </div>`
      )
      .join("");
  }

  function drawMelodyCanvas() {
    const canvas = $("melodyCanvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const bars = state.blueprint.melodyBars || [];
    const totalSteps = bars.length * 16;
    const stepW = w / Math.max(1, totalSteps);

    ctx.strokeStyle = "rgba(148,163,184,0.16)";
    for (let b = 1; b < bars.length; b++) {
      ctx.beginPath(); ctx.moveTo(b * 16 * stepW, 0); ctx.lineTo(b * 16 * stepW, h); ctx.stroke();
    }

    // Cyan Lead Instrument Layer
    bars.forEach((steps, bIdx) => {
      steps.forEach((midi, sIdx) => {
        if (!midi) return;
        const x = (bIdx * 16 + sIdx) * stepW;
        const normY = 1 - Math.max(0, Math.min(1, (midi - 55) / 30));
        const y = 10 + normY * (h - 24);
        const isPlay = engine.isPlaying && lastTickInfo && lastTickInfo.barInCycle === bIdx && lastTickInfo.stepInBar === sIdx;
        ctx.fillStyle = isPlay ? "#7dd3fc" : "rgba(56, 189, 248, 0.72)";
        ctx.fillRect(x + 1, y, Math.max(4, stepW - 2), 5);
      });
    });

    // Gold Articulated Vocal Contour Overlay
    const contour = [0, 2, 4, 3, 5, 4, 2, 1];
    ctx.strokeStyle = "#f5d76e";
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let i = 0; i < 16; i++) {
      const x = (i * 4 + 1) * stepW;
      const deg = contour[i % contour.length];
      const y = h * 0.56 - deg * 7;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
      ctx.fillStyle = "#f5d76e";
      ctx.fillRect(x - 2, y - 3, 8, 6);
    }
    ctx.stroke();
  }

  function renderMixerRack() {
    $("mixerRack").innerHTML = Suite.TRACK_DEFS.map((def) => {
      const m = engine.mixer[def.id];
      const opts = (TIMBRE_OPTIONS[def.id] || ["default"])
        .map((t) => {
          const cur = def.id === "vocal" ? state.voiceType : state.trackTimbres && state.trackTimbres[def.id];
          return `<option value="${t}" ${cur === t ? "selected" : ""}>${t.replace(/_/g, " ")}</option>`;
        })
        .join("");

      const vocalClass = def.id === "vocal" ? "strip-vocal" : "";

      return `
        <div class="mixer-strip ${vocalClass}">
          <div class="strip-head">
            <div class="strip-name">${def.name}</div>
            <div class="strip-latin">${def.latin}</div>
          </div>
          <div class="strip-ms-row">
            <button class="${m.mute ? "muted" : ""}" data-track-mute="${def.id}">M</button>
            <button class="${m.solo ? "soloed" : ""}" data-track-solo="${def.id}">S</button>
          </div>
          <div class="fader-stage">
            <div class="vu-meter-vert"><div id="vu_${def.id}" class="vu-fill-vert"></div></div>
            <input class="fader-vert" type="range" min="0" max="1" step="0.01" value="${m.volume}" data-track-vol="${def.id}" />
          </div>
          <div id="volNum_${def.id}" class="strip-vol-num">${Math.round(m.volume * 100)}%</div>
          <div class="strip-slider-row">
            <label><span>Pan</span><span>${m.pan.toFixed(1)}</span></label>
            <input type="range" min="-1" max="1" step="0.05" value="${m.pan}" data-track-pan="${def.id}" />
          </div>
          <div class="strip-slider-row">
            <label><span>Rev</span><span>${Math.round(m.reverb * 100)}</span></label>
            <input type="range" min="0" max="1" step="0.01" value="${m.reverb}" data-track-rev="${def.id}" />
          </div>
          <select data-track-timbre="${def.id}" style="font-size:10px; padding:3px 4px;">${opts}</select>
        </div>`;
    }).join("");
  }

  function renderLyricsStudio() {
    const song = state.song;
    if (!song) return;
    $("songTitleDisplay").textContent = song.title;

    $("toggleMeaning").classList.toggle("btn-active", state.lyricDisplay.meaning);
    $("togglePron").classList.toggle("btn-active", state.lyricDisplay.pron);
    $("toggleChords").classList.toggle("btn-active", state.lyricDisplay.chords);
    $("toggleLcx").classList.toggle("btn-active", state.lyricDisplay.lcx);

    if (state.lyricDisplay.lcx) {
      $("lyricsContainer").style.display = "none";
      $("lcxPreviewContainer").style.display = "flex";
      $("lcxPreviewCode").textContent = Suite.buildLinguaCodexWorkflow(state);
      return;
    }

    $("lyricsContainer").style.display = "flex";
    $("lcxPreviewContainer").style.display = "none";

    $("lyricsContainer").innerHTML = song.sections
      .map((sec, sIdx) => {
        const isPlaySec = sec.id === state.currentPlaySectionId;
        const linesHtml = sec.lines
          .map((line, lIdx) => {
            const isPlayLine = isPlaySec && lIdx === state.currentPlayLineIdx;
            const lineKey = `${sIdx}_${lIdx}`;
            const isEditing = state.editingLineKey === lineKey;
            const wordsHtml = line.la
              .split(/\s+/)
              .map((w) => `<span class="latin-word" data-inspect-word="${escapeAttr(w)}">${escapeHtml(w)}</span>`)
              .join(" ");

            return `
              <div class="lyric-line-box ${isPlayLine ? "active-line" : ""}" id="lyric_${sec.id}_${lIdx}">
                <div class="lyric-line-head">
                  <div class="lyric-latin-row">${wordsHtml}</div>
                  <button class="btn-line-edit" data-toggle-edit="${lineKey}" title="Edit Latin line">
                    <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path d="M12 20h9"></path>
                      <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path>
                    </svg>
                  </button>
                </div>
                ${isEditing ? `<input class="lyric-edit-input" type="text" value="${escapeAttr(line.la)}" data-edit-sec="${sIdx}" data-edit-line="${lIdx}" />` : ""}
                ${state.lyricDisplay.meaning ? `<div class="lyric-subline">${escapeHtml(line.en)}</div>` : ""}
                ${state.lyricDisplay.pron ? `<div class="lyric-pron">/${escapeHtml(line.pron)}/</div>` : ""}
                ${state.lyricDisplay.chords ? `<div class="lyric-chords-cue">Chords: ${line.chords.join(" → ")} · Bar ${line.barStart}</div>` : ""}
              </div>`;
          })
          .join("");

        return `
          <div class="lyric-section-card ${isPlaySec ? "active-section" : ""}">
            <div class="lyric-section-header">
              <span class="lyric-section-title">${sec.name} · <em>${sec.latinName}</em></span>
              <span class="badge">Bars ${sec.startBar}–${sec.startBar + sec.bars - 1}</span>
            </div>
            ${linesHtml}
            <div class="section-rewrite-row">
              <input type="text" placeholder="Custom message for this section..." value="${escapeAttr(sec.focusPrompt || "")}" data-focus-input="${sIdx}" />
              <button data-rewrite-sec="${sIdx}">Rewrite</button>
            </div>
          </div>`;
      })
      .join("");
  }

  function updateLyriaPromptPreview() {
    $("lyriaPromptPreview").value = Suite.buildLyriaPrompt(state);
  }

  function animationLoop() {
    const canvas = $("masterVisualizer");
    if (canvas) {
      const ctx = canvas.getContext("2d");
      const w = canvas.width;
      const h = canvas.height;
      ctx.clearRect(0, 0, w, h);

      const bins = new Uint8Array(64);
      const hasData = engine.isPlaying && engine.getAnalyserData(bins);
      const barCount = 24;
      const bw = w / barCount;
      for (let i = 0; i < barCount; i++) {
        const val = hasData ? bins[i] / 255 : 0.06;
        const bh = Math.max(2, val * (h - 4));
        ctx.fillStyle = val > 0.72 ? "#f5d76e" : "#d4af37";
        ctx.fillRect(i * bw + 1, h - bh, Math.max(2, bw - 2), bh);
      }
    }

    if (lastTickInfo && lastTickInfo.peaks) {
      Suite.TRACK_DEFS.forEach((def) => {
        const fill = $("vu_" + def.id);
        if (fill) {
          const pct = engine.isPlaying ? Math.round((lastTickInfo.peaks[def.id] || 0) * 100) : 0;
          fill.style.height = pct + "%";
        }
      });
    }

    root.requestAnimationFrame(animationLoop);
  }

  function wireEvents() {
    $("btnPlayPause").addEventListener("click", () => {
      if (engine.isPlaying) {
        engine.pause();
        if (root.speechSynthesis) root.speechSynthesis.cancel();
        $("btnPlayPause").querySelector("span").textContent = "Play";
      } else {
        lastSpokenKey = null;
        engine.start(0);
        $("btnPlayPause").querySelector("span").textContent = "Pause";
      }
    });

    $("btnStop").addEventListener("click", () => {
      engine.stop();
      if (root.speechSynthesis) root.speechSynthesis.cancel();
      lastSpokenKey = null;
      $("btnPlayPause").querySelector("span").textContent = "Play";
      $("transportReadout").textContent = "01:1:01";
      state.currentPlaySectionId = null;
      state.currentPlayLineIdx = -1;
      renderArrangementBar();
      renderLyricsStudio();
    });

    $("btnLoopMode").addEventListener("click", () => {
      engine.loopMode = engine.loopMode === "song" ? "section" : "song";
      $("btnLoopMode").querySelector("span").textContent = engine.loopMode === "song" ? "Song" : "Section";
      showToast(engine.loopMode === "section" ? "Looping selected section." : "Looping full song.");
    });

    $("bpmSlider").addEventListener("input", (e) => {
      state.bpmOverride = Number(e.target.value);
      recomputeBlueprint(true);
      renderFusionBanner();
      updateLyriaPromptPreview();
    });

    $("bpmInput").addEventListener("change", (e) => {
      state.bpmOverride = Math.max(60, Math.min(180, Number(e.target.value) || 116));
      recomputeBlueprint(true);
      renderFusionBanner();
      updateLyriaPromptPreview();
    });

    $("keySelect").addEventListener("change", (e) => {
      state.key = e.target.value;
      recomputeBlueprint(true);
      renderFusionBanner();
      renderChordRibbon();
      drawMelodyCanvas();
      updateLyriaPromptPreview();
    });

    $("scaleSelect").addEventListener("change", (e) => {
      state.scale = e.target.value;
      recomputeBlueprint(true);
      renderFusionBanner();
      renderChordRibbon();
      drawMelodyCanvas();
      updateLyriaPromptPreview();
    });

    $("masterVolSlider").addEventListener("input", (e) => {
      engine.updateMasterVolume(e.target.value);
    });

    $("btnThemeToggle").addEventListener("click", () => {
      state.theme = state.theme === "codex-dark" ? "parchment" : "codex-dark";
      document.documentElement.setAttribute("data-theme", state.theme);
    });

    $("btnExportToggle").addEventListener("click", (e) => {
      e.stopPropagation();
      $("exportMenu").classList.toggle("open");
    });
    document.addEventListener("click", () => $("exportMenu").classList.remove("open"));

    $("btnExportWav").addEventListener("click", async () => {
      showToast("Rendering mastered 44.1kHz stereo WAV with Latin vocals...");
      try {
        const blob = await engine.renderSongToWavBlob(state);
        Suite.triggerDownload(blob, slugify(state.song.title) + ".wav", "audio/wav");
        showToast("WAV exported!");
      } catch (err) {
        showToast("WAV render error: " + err.message);
      }
    });

    $("btnExportMidi").addEventListener("click", () => {
      const blob = Suite.exportMidiBlob(state);
      Suite.triggerDownload(blob, slugify(state.song.title) + ".mid", "audio/midi");
      showToast("Multi-track MIDI exported!");
    });

    $("btnExportMd").addEventListener("click", () => {
      const md = Suite.exportLyricMarkdown(state);
      Suite.triggerDownload(md, slugify(state.song.title) + "_lyrics.md", "text/markdown");
      showToast("Lyric sheet exported!");
    });

    $("btnExportLcx").addEventListener("click", () => {
      const lcx = Suite.buildLinguaCodexWorkflow(state);
      Suite.triggerDownload(lcx, slugify(state.song.title) + ".lcx", "text/plain");
      showToast("Lingua Codex (.lcx) exported!");
    });

    $("btnSaveJson").addEventListener("click", () => {
      const payload = JSON.stringify({
        prompt: state.prompt,
        selectedMoods: state.selectedMoods,
        selectedEmojis: state.selectedEmojis,
        register: state.register,
        structure: state.structure,
        pronunciationMode: state.pronunciationMode,
        voiceType: state.voiceType,
        genreWeights: state.genreWeights,
        routing: state.routing,
        key: state.key,
        scale: state.scale,
        bpmOverride: state.bpmOverride,
        song: state.song
      }, null, 2);
      Suite.triggerDownload(payload, slugify(state.song.title) + "_project.json", "application/json");
      showToast("Project JSON saved!");
    });

    $("btnLoadJson").addEventListener("click", () => $("loadJsonInput").click());
    $("loadJsonInput").addEventListener("change", (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const data = JSON.parse(reader.result);
          Object.assign(state, data);
          $("meaningPrompt").value = state.prompt || "";
          $("registerSelect").value = state.register;
          $("structureSelect").value = state.structure;
          $("pronunciationSelect").value = state.pronunciationMode;
          $("voiceTypeSelect").value = state.voiceType || "tenor";
          recomputeBlueprint(false);
          if (!state.song) composeLyrics();
          renderAll();
          showToast("Project loaded!");
        } catch (err) {
          showToast("Invalid project file.");
        }
      };
      reader.readAsText(file);
    });

    $("meaningPrompt").value = state.prompt;
    $("meaningPrompt").addEventListener("input", (e) => {
      state.prompt = e.target.value;
      updateLyriaPromptPreview();
    });

    $("moodChips").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-mood]");
      if (!btn) return;
      const id = btn.dataset.mood;
      const idx = state.selectedMoods.indexOf(id);
      if (idx >= 0) state.selectedMoods.splice(idx, 1);
      else state.selectedMoods.push(id);
      renderMoodAndEmojiChips();
    });

    $("emojiChips").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-emoji]");
      if (!btn) return;
      const em = btn.dataset.emoji;
      const idx = state.selectedEmojis.indexOf(em);
      if (idx >= 0) state.selectedEmojis.splice(idx, 1);
      else state.selectedEmojis.push(em);
      renderMoodAndEmojiChips();
    });

    $("registerSelect").addEventListener("change", (e) => { state.register = e.target.value; });
    $("structureSelect").addEventListener("change", (e) => { state.structure = e.target.value; });
    $("pronunciationSelect").addEventListener("change", (e) => { state.pronunciationMode = e.target.value; });
    $("voiceTypeSelect").addEventListener("change", (e) => {
      state.voiceType = e.target.value;
      if (state.trackTimbres) state.trackTimbres.vocal = state.voiceType;
      renderMixerRack();
    });
    $("chkLiveSpeech").addEventListener("change", (e) => {
      state.liveSpeech = e.target.checked;
    });

    $("btnComposeAll").addEventListener("click", () => {
      composeFullSong(true);
      showToast("New Latin song & music composed!");
    });
    $("btnRegenMusic").addEventListener("click", () => {
      state.seed = Math.floor(Math.random() * 99999) + 1;
      recomputeBlueprint(false);
      renderAll();
      showToast("Music arrangement regenerated!");
    });
    $("btnRegenLyrics").addEventListener("click", () => {
      state.seed = Math.floor(Math.random() * 99999) + 1;
      composeLyrics();
      renderLyricsStudio();
      renderArrangementBar();
      updateLyriaPromptPreview();
      showToast("Latin lyrics regenerated!");
    });

    const dropzone = $("mediaDropzone");
    dropzone.addEventListener("click", () => $("mediaFileInput").click());
    dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("dragover"); });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      handleMediaFiles(e.dataTransfer.files);
    });
    $("mediaFileInput").addEventListener("change", (e) => handleMediaFiles(e.target.files));

    $("mediaAnalysisList").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-remove-media]");
      if (!btn) return;
      const idx = Number(btn.dataset.removeMedia);
      const removed = state.mediaInsights.splice(idx, 1)[0];
      if (removed && removed.kind === "audio") {
        state.mediaAudioBuffer = null;
        state.layerMediaAudio = false;
      }
      renderMediaList();
    });

    // 4-Tab Center Switcher
    [
      ["tabBtnFusion", "tabFusion"],
      ["tabBtnSeq", "tabSeq"],
      ["tabBtnMixer", "tabMixer"],
      ["tabBtnAi", "tabAi"]
    ].forEach(([btnId, paneId]) => {
      $(btnId).addEventListener("click", () => {
        document.querySelectorAll(".studio-tab").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
        $(btnId).classList.add("active");
        $(paneId).classList.add("active");
      });
    });

    $("presetRow").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-preset]");
      if (!btn) return;
      const preset = Suite.FUSION_PRESETS.find((p) => p.id === btn.dataset.preset);
      if (!preset) return;
      state.genreWeights = Object.assign({}, preset.weights);
      state.key = preset.key;
      state.scale = preset.scale;
      state.bpmOverride = null;
      state.register = preset.register;
      $("registerSelect").value = preset.register;
      recomputeBlueprint(false);
      renderAll();
      showToast(`Applied fusion preset: ${preset.name}`);
    });

    $("genreGrid").addEventListener("click", (e) => {
      const top = e.target.closest("[data-toggle-genre]");
      if (!top) return;
      const id = top.dataset.toggleGenre;
      if (state.genreWeights[id] > 0) {
        if (Object.keys(state.genreWeights).filter((k) => state.genreWeights[k] > 0).length <= 1) {
          showToast("Keep at least 1 active genre.");
          return;
        }
        delete state.genreWeights[id];
      } else {
        const activeCount = Object.keys(state.genreWeights).filter((k) => state.genreWeights[k] > 0).length;
        if (activeCount >= 4) {
          showToast("Maximum 4 genres can be fused at once.");
          return;
        }
        state.genreWeights[id] = 35;
      }
      state.bpmOverride = null;
      recomputeBlueprint(false);
      renderAll();
    });

    $("genreGrid").addEventListener("input", (e) => {
      const slider = e.target.closest("[data-weight-genre]");
      if (!slider) return;
      const id = slider.dataset.weightGenre;
      const val = Number(slider.value);
      if (val === 0) delete state.genreWeights[id];
      else state.genreWeights[id] = val;
      recomputeBlueprint(false);
      renderFusionBanner();
      renderGenreGrid();
      drawFusionPad();
      renderChordRibbon();
      drawMelodyCanvas();
      updateLyriaPromptPreview();
    });

    const pad = $("fusionPad");
    function handleMorphMove(clientX, clientY) {
      const rect = pad.getBoundingClientRect();
      state.morphX = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
      state.morphY = Math.max(0, Math.min(1, (clientY - rect.top) / rect.height));
      const activeIds = Object.entries(state.blueprint.weights)
        .sort((a, b) => b[1] - a[1])
        .map(([id]) => id);
      if (activeIds.length >= 2) {
        const cornerWeights = [
          (1 - state.morphX) * (1 - state.morphY),
          state.morphX * (1 - state.morphY),
          (1 - state.morphX) * state.morphY,
          state.morphX * state.morphY
        ];
        activeIds.slice(0, 4).forEach((id, idx) => {
          state.genreWeights[id] = Math.max(5, Math.round(cornerWeights[idx] * 100));
        });
        recomputeBlueprint(true);
        renderFusionBanner();
        renderGenreGrid();
        drawFusionPad();
        updateLyriaPromptPreview();
      } else {
        drawFusionPad();
      }
    }
    pad.addEventListener("pointerdown", (e) => {
      draggingMorph = true;
      pad.setPointerCapture(e.pointerId);
      handleMorphMove(e.clientX, e.clientY);
    });
    pad.addEventListener("pointermove", (e) => {
      if (draggingMorph) handleMorphMove(e.clientX, e.clientY);
    });
    pad.addEventListener("pointerup", () => (draggingMorph = false));
    $("btnResetMorph").addEventListener("click", () => {
      state.morphX = 0.5;
      state.morphY = 0.5;
      drawFusionPad();
    });

    [
      ["routeDrums", "drums"],
      ["routeBass", "bass"],
      ["routeChords", "chords"],
      ["routeLead", "lead"],
      ["routeAtmosphere", "atmosphere"]
    ].forEach(([elId, pillar]) => {
      $(elId).addEventListener("change", (e) => {
        state.routing[pillar] = e.target.value;
        recomputeBlueprint(false);
        renderAll();
      });
    });

    $("arrangementBar").addEventListener("click", (e) => {
      const pill = e.target.closest("[data-select-section]");
      if (!pill) return;
      state.selectedSectionId = pill.dataset.selectSection;
      renderArrangementBar();
      const sec = state.song.sections.find((s) => s.id === state.selectedSectionId);
      if (sec && engine.isPlaying) {
        engine.currentStepGlobal = (sec.startBar - 1) * 16;
      }
    });

    $("sequencerGrid").addEventListener("click", (e) => {
      const stepBtn = e.target.closest("[data-seq-step]");
      if (!stepBtn) return;
      const row = stepBtn.dataset.seqRow;
      const step = Number(stepBtn.dataset.seqStep);
      state.blueprint.drums[row][step] = state.blueprint.drums[row][step] ? 0 : 1;
      renderSequencerGrid();
    });

    $("chordRibbon").addEventListener("click", (e) => {
      const slot = e.target.closest("[data-audition-chord]");
      if (!slot) return;
      const chord = state.blueprint.chords[Number(slot.dataset.auditionChord)];
      if (chord) engine.previewChord(chord.midiNotes, state.trackTimbres.chords, state.blueprint.fx);
    });

    $("mixerRack").addEventListener("click", (e) => {
      const mBtn = e.target.closest("[data-track-mute]");
      const sBtn = e.target.closest("[data-track-solo]");
      if (mBtn) {
        const id = mBtn.dataset.trackMute;
        engine.setTrackParam(id, "mute", !engine.mixer[id].mute);
        renderMixerRack();
      } else if (sBtn) {
        const id = sBtn.dataset.trackSolo;
        engine.setTrackParam(id, "solo", !engine.mixer[id].solo);
        renderMixerRack();
      }
    });

    $("mixerRack").addEventListener("input", (e) => {
      const vol = e.target.closest("[data-track-vol]");
      const pan = e.target.closest("[data-track-pan]");
      const rev = e.target.closest("[data-track-rev]");
      if (vol) {
        const id = vol.dataset.trackVol;
        engine.setTrackParam(id, "volume", Number(vol.value));
        const num = $("volNum_" + id);
        if (num) num.textContent = Math.round(Number(vol.value) * 100) + "%";
      }
      if (pan) engine.setTrackParam(pan.dataset.trackPan, "pan", Number(pan.value));
      if (rev) engine.setTrackParam(rev.dataset.trackRev, "reverb", Number(rev.value));
    });

    $("mixerRack").addEventListener("change", (e) => {
      const sel = e.target.closest("[data-track-timbre]");
      if (sel) {
        const id = sel.dataset.trackTimbre;
        state.trackTimbres[id] = sel.value;
        if (id === "vocal") {
          state.voiceType = sel.value;
          $("voiceTypeSelect").value = sel.value;
        }
      }
    });

    [
      ["fxReverb", "reverb", "fxReverbVal", (v) => Math.round(v * 100) + "%"],
      ["fxDelay", "delay", "fxDelayVal", (v) => Math.round(v * 100) + "%"],
      ["fxCutoff", "cutoff", "fxCutoffVal", (v) => v + " Hz"],
      ["fxWarmth", "warmth", "fxWarmthVal", (v) => Math.round(v * 100) + "%"],
      ["fxChoir", "choirBlend", "fxChoirVal", (v) => Math.round(v * 100) + "%"],
      ["fxVocalPresence", "vocalPresence", "fxVocalPresenceVal", (v) => Math.round(v * 100) + "%"]
    ].forEach(([elId, key, valId, fmt]) => {
      $(elId).addEventListener("input", (e) => {
        const v = Number(e.target.value);
        state.blueprint.fx[key] = v;
        $(valId).textContent = fmt(v);
        engine.updateFX(state.blueprint.fx, state.blueprint.bpm);
      });
    });

    $("toggleMeaning").addEventListener("click", () => { state.lyricDisplay.meaning = !state.lyricDisplay.meaning; renderLyricsStudio(); });
    $("togglePron").addEventListener("click", () => { state.lyricDisplay.pron = !state.lyricDisplay.pron; renderLyricsStudio(); });
    $("toggleChords").addEventListener("click", () => { state.lyricDisplay.chords = !state.lyricDisplay.chords; renderLyricsStudio(); });
    $("toggleLcx").addEventListener("click", () => { state.lyricDisplay.lcx = !state.lyricDisplay.lcx; renderLyricsStudio(); });

    $("lyricsContainer").addEventListener("click", (e) => {
      const editBtn = e.target.closest("[data-toggle-edit]");
      if (editBtn) {
        const key = editBtn.dataset.toggleEdit;
        state.editingLineKey = state.editingLineKey === key ? null : key;
        renderLyricsStudio();
        return;
      }

      const wEl = e.target.closest("[data-inspect-word]");
      if (wEl) {
        const info = Suite.lookupLatinWord(wEl.dataset.inspectWord);
        if (info) {
          $("lexWordTitle").textContent = info.word;
          $("lexWordPron").textContent = "/" + info.classical + "/";
          $("lexWordMeaning").textContent = "Meaning: " + info.en;
          $("lexWordGram").textContent = `${info.gram} · ${info.note}`;
        }
        return;
      }

      const rwBtn = e.target.closest("[data-rewrite-sec]");
      if (rwBtn) {
        const sIdx = Number(rwBtn.dataset.rewriteSec);
        const inp = document.querySelector(`[data-focus-input="${sIdx}"]`);
        const focusText = inp ? inp.value : state.prompt;
        state.song.sections[sIdx] = Suite.rewriteSection(
          state.song.sections[sIdx],
          focusText,
          state.register,
          state.pronunciationMode,
          state.blueprint
        );
        renderLyricsStudio();
        updateLyriaPromptPreview();
        showToast(`Rewrote ${state.song.sections[sIdx].name} in Latin.`);
      }
    });

    $("lyricsContainer").addEventListener("change", (e) => {
      const inp = e.target.closest("[data-edit-sec]");
      if (!inp) return;
      const sIdx = Number(inp.dataset.editSec);
      const lIdx = Number(inp.dataset.editLine);
      const line = state.song.sections[sIdx].lines[lIdx];
      line.la = inp.value;
      line.vowels = Suite.extractVowels(line.la);
      line.syllables = Suite.syllabifyLatinLine(line.la, state.pronunciationMode);
      line.pron =
        state.pronunciationMode === "ecclesiastical"
          ? Suite.toEcclesiasticalPronunciation(line.la)
          : Suite.toClassicalPronunciation(line.la);
      state.editingLineKey = null;
      renderLyricsStudio();
      updateLyriaPromptPreview();
    });

    const savedKey = localStorage.getItem(STORAGE_KEY_API);
    if (savedKey) {
      $("geminiKeyInput").value = savedKey;
      $("aiKeyStatusPill").textContent = "AI: Key Loaded";
      $("aiKeyStatusPill").classList.add("badge-emerald");
    }

    $("geminiKeyInput").addEventListener("input", () => {
      const k = $("geminiKeyInput").value.trim();
      if ($("saveKeyCheckbox").checked && k) localStorage.setItem(STORAGE_KEY_API, k);
      $("aiKeyStatusPill").textContent = k ? "AI: Key Ready" : "AI: Offline Ready";
      $("aiKeyStatusPill").classList.toggle("badge-emerald", Boolean(k));
    });

    $("btnClearKey").addEventListener("click", () => {
      $("geminiKeyInput").value = "";
      localStorage.removeItem(STORAGE_KEY_API);
      $("aiKeyStatusPill").textContent = "AI: Offline Ready";
      $("aiKeyStatusPill").classList.remove("badge-emerald");
      showToast("Gemini API key cleared.");
    });

    $("btnCopyLyriaPrompt").addEventListener("click", () => {
      navigator.clipboard.writeText($("lyriaPromptPreview").value).then(
        () => showToast("Lyria prompt copied to clipboard!"),
        () => showToast("Select and copy the prompt text.")
      );
    });

    $("btnAiLyrics").addEventListener("click", runAiLyrics);
    $("btnAiLyria").addEventListener("click", runAiLyria);
    $("btnAiTts").addEventListener("click", runAiTts);

    document.addEventListener("keydown", (e) => {
      if (e.code !== "Space") return;
      const tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      e.preventDefault();
      $("btnPlayPause").click();
    });

    $("btnDownloadLyria").addEventListener("click", () => {
      if (state.aiBlobs.lyria) Suite.triggerDownload(state.aiBlobs.lyria, slugify(state.song.title) + "_lyria.mp3", "audio/mpeg");
    });
    $("btnDownloadTts").addEventListener("click", () => {
      if (state.aiBlobs.tts) Suite.triggerDownload(state.aiBlobs.tts, slugify(state.song.title) + "_vocals.wav", "audio/wav");
    });
    $("btnLoadTtsMixer").addEventListener("click", async () => {
      if (!state.aiBlobs.tts) return;
      try {
        const buf = await state.aiBlobs.tts.arrayBuffer();
        const AudioCtx = root.AudioContext || root.webkitAudioContext;
        const tmp = new AudioCtx();
        state.mediaAudioBuffer = await tmp.decodeAudioData(buf);
        tmp.close();
        state.layerMediaAudio = true;
        showToast("TTS Latin vocal layered into DAW Sample Track!");
      } catch (err) {
        showToast("Could not decode TTS WAV: " + err.message);
      }
    });
  }

  async function handleMediaFiles(fileList) {
    const files = Array.from(fileList || []);
    for (const file of files) {
      try {
        if (file.type.startsWith("image/")) {
          const info = await Suite.analyzeImageFile(file);
          state.mediaInsights.push(info);
          state.genreWeights = Object.assign({}, info.suggestedGenres);
          state.scale = info.suggestedScale;
          state.bpmOverride = info.suggestedBpm;
          recomputeBlueprint(false);
          composeLyrics();
          showToast(`Analyzed image "${file.name}" -> adapted music & Latin mood!`);
        } else if (file.type.startsWith("audio/")) {
          const info = await Suite.analyzeAudioFile(file);
          state.mediaInsights.push(info);
          state.mediaAudioBuffer = info.audioBuffer;
          state.genreWeights = Object.assign({}, info.suggestedGenres);
          state.bpmOverride = info.suggestedBpm;
          recomputeBlueprint(false);
          composeLyrics();
          showToast(`Analyzed audio "${file.name}" (~${info.metrics.bpm} BPM)!`);
        } else {
          const text = await file.text();
          state.mediaInsights.push({ kind: "text", name: file.name, excerpt: text.slice(0, 140), tags: ["Text Inspiration"] });
          state.prompt = (state.prompt ? state.prompt + "\n" : "") + text.slice(0, 280);
          $("meaningPrompt").value = state.prompt;
          composeLyrics();
          showToast(`Loaded text prompt from "${file.name}".`);
        }
      } catch (err) {
        showToast("Media error: " + err.message);
      }
    }
    renderAll();
  }

  async function runAiLyrics() {
    const apiKey = $("geminiKeyInput").value.trim();
    const status = $("aiStatusText");
    status.textContent = "Generating Latin lyrics...";
    try {
      const res = await Suite.GeminiBridge.generateAILatinLyrics({
        apiKey,
        model: $("aiLyricModel").value,
        prompt: state.prompt,
        mediaInsights: state.mediaInsights,
        register: state.register,
        structure: state.structure,
        pronunciationMode: state.pronunciationMode,
        fusionSummary: state.blueprint.hybridName.en
      });
      if (res.bpm) state.bpmOverride = Math.max(60, Math.min(180, Number(res.bpm)));
      if (res.key && Suite.NOTE_NAMES.includes(res.key)) state.key = res.key;
      recomputeBlueprint(false);

      let barCursor = 1;
      const chordNames = state.blueprint.chords.map((c) => c.name);
      state.song = {
        title: res.title || "Carmen Novum",
        subtitle: state.prompt,
        register: state.register,
        structure: state.structure,
        pronunciationMode: state.pronunciationMode,
        totalBars: (res.sections || []).length * 4 || 4,
        sections: (res.sections || []).map((sec, idx) => {
          const startBar = barCursor;
          barCursor += 4;
          return {
            id: sec.id || "sec_" + idx,
            name: sec.name || "Section " + (idx + 1),
            latinName: sec.latinName || sec.name || "Pars",
            bars: 4,
            startBar,
            intensity: idx === 0 ? 0.5 : 0.88,
            focusPrompt: "",
            lines: (sec.lines || []).map((l, lIdx) => ({
              la: l.la || "",
              en: l.en || "",
              pron: l.pron || Suite.toClassicalPronunciation(l.la || ""),
              vowels: Suite.extractVowels(l.la || ""),
              syllables: Suite.syllabifyLatinLine(l.la || "", state.pronunciationMode),
              chords: [chordNames[(lIdx * 2) % chordNames.length], chordNames[(lIdx * 2 + 1) % chordNames.length]],
              barStart: startBar + lIdx * 2
            }))
          };
        })
      };
      state.song.totalBars = barCursor - 1;
      renderAll();
      status.textContent = "AI Lyrics Ready";
      showToast("AI Latin lyrics loaded into studio!");
    } catch (err) {
      status.textContent = "Error";
      showToast("AI Lyrics failed: " + err.message);
    }
  }

  async function runAiLyria() {
    const apiKey = $("geminiKeyInput").value.trim();
    const status = $("aiStatusText");
    status.textContent = "Rendering with Lyria 3.5...";
    try {
      const refImgs = state.mediaInsights.filter((m) => m.kind === "image");
      const res = await Suite.GeminiBridge.generateLyriaTrack({
        apiKey,
        model: $("aiMusicModel").value,
        promptText: $("lyriaPromptPreview").value,
        referenceImages: refImgs
      });
      if (state.aiUrls.lyria) URL.revokeObjectURL(state.aiUrls.lyria);
      state.aiBlobs.lyria = res.audioBlob;
      state.aiUrls.lyria = URL.createObjectURL(res.audioBlob);
      $("lyriaAudioPlayer").src = state.aiUrls.lyria;
      $("lyriaPlayerWrap").style.display = "flex";
      status.textContent = "Lyria Track Ready";
      showToast("Lyria 3.5 studio track generated!");
    } catch (err) {
      status.textContent = "Error";
      showToast("Lyria 3.5 failed: " + err.message);
    }
  }

  async function runAiTts() {
    const apiKey = $("geminiKeyInput").value.trim();
    const status = $("aiStatusText");
    status.textContent = "Generating Latin TTS...";
    try {
      const allText = state.song.sections.map((s) => s.lines.map((l) => l.la).join("\n")).join("\n\n");
      const res = await Suite.GeminiBridge.generateLatinTTS({
        apiKey,
        voice: $("aiTtsVoice").value,
        text: allText,
        style: state.pronunciationMode === "classical" ? "Classical Roman Latin with hard C" : "Ecclesiastical choral Latin"
      });
      if (state.aiUrls.tts) URL.revokeObjectURL(state.aiUrls.tts);
      state.aiBlobs.tts = res.audioBlob;
      state.aiUrls.tts = URL.createObjectURL(res.audioBlob);
      $("ttsAudioPlayer").src = state.aiUrls.tts;
      $("ttsPlayerWrap").style.display = "flex";
      status.textContent = "Vocal TTS Ready";
      showToast("Latin vocal audio ready!");
    } catch (err) {
      status.textContent = "Error";
      showToast("Latin TTS failed: " + err.message);
    }
  }

  engine.setStateProvider(() => state);
  engine.setCallbacks(
    (tick) => {
      lastTickInfo = tick;
      $("transportReadout").textContent = `${String(tick.bar).padStart(2, "0")}:${tick.beat}:${String(tick.step).padStart(2, "0")}`;

      const lineIdx = Math.floor(tick.sectionBarOffset / 2) % tick.section.lines.length;
      const changedLine = state.currentPlaySectionId !== tick.section.id || state.currentPlayLineIdx !== lineIdx;

      state.currentPlaySectionId = tick.section.id;
      state.currentPlayLineIdx = lineIdx;

      renderSequencerGrid();
      renderChordRibbon();
      drawMelodyCanvas();

      if (changedLine) {
        renderArrangementBar();
        renderLyricsStudio();
        const activeEl = $("lyric_" + tick.section.id + "_" + lineIdx);
        if (activeEl) activeEl.scrollIntoView({ block: "nearest", behavior: "smooth" });

        const spkKey = tick.section.id + "_" + lineIdx;
        if (state.liveSpeech && root.speechSynthesis && lastSpokenKey !== spkKey) {
          lastSpokenKey = spkKey;
          const lineObj = tick.section.lines[lineIdx];
          if (lineObj) {
            root.speechSynthesis.cancel();
            const utt = new SpeechSynthesisUtterance(lineObj.pron || lineObj.la);
            utt.rate = 0.88;
            utt.pitch = state.voiceType === "soprano" ? 1.25 : state.voiceType === "baritone" ? 0.78 : 0.95;
            root.speechSynthesis.speak(utt);
          }
        }
      }
    },
    () => {
      lastTickInfo = null;
      renderSequencerGrid();
      drawMelodyCanvas();
    }
  );

  function saveProjectLocal() {
    try {
      localStorage.setItem(
        STORAGE_KEY_PROJECT,
        JSON.stringify({
          prompt: state.prompt,
          selectedMoods: state.selectedMoods,
          selectedEmojis: state.selectedEmojis,
          register: state.register,
          structure: state.structure,
          pronunciationMode: state.pronunciationMode,
          voiceType: state.voiceType,
          genreWeights: state.genreWeights,
          routing: state.routing,
          key: state.key,
          scale: state.scale,
          bpmOverride: state.bpmOverride
        })
      );
    } catch (_) {}
  }

  function restoreProjectLocal() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY_PROJECT);
      if (raw) Object.assign(state, JSON.parse(raw));
    } catch (_) {}
  }

  function applyUrlParams() {
    const params = new URLSearchParams(root.location.search || "");
    if (![...params.keys()].length) return null;

    if (params.has("prompt")) state.prompt = params.get("prompt");
    if (params.has("moods")) state.selectedMoods = params.get("moods").split(",").map((s) => s.trim()).filter(Boolean);
    if (params.has("emojis")) state.selectedEmojis = params.get("emojis").split(",").map((s) => s.trim()).filter(Boolean);
    if (params.has("genres")) {
      const weights = {};
      params.get("genres").split(",").forEach((pair) => {
        const [k, v] = pair.split(":");
        if (k && Suite.GENRES[k.trim()] && Number(v) > 0) weights[k.trim()] = Number(v);
      });
      if (Object.keys(weights).length) state.genreWeights = weights;
    }
    if (params.has("key") && Suite.NOTE_NAMES.includes(params.get("key"))) state.key = params.get("key");
    if (params.has("scale") && Suite.SCALES[params.get("scale")]) state.scale = params.get("scale");
    if (params.has("bpm")) state.bpmOverride = Math.max(60, Math.min(180, Number(params.get("bpm")) || 116));
    if (params.has("register")) state.register = params.get("register");
    if (params.has("structure")) state.structure = params.get("structure");
    if (params.has("pronunciation")) state.pronunciationMode = params.get("pronunciation");
    if (params.has("voice") && TIMBRE_OPTIONS.vocal.includes(params.get("voice"))) state.voiceType = params.get("voice");
    if (params.has("routeDrums")) state.routing.drums = params.get("routeDrums");
    if (params.has("routeBass")) state.routing.bass = params.get("routeBass");
    if (params.has("routeChords")) state.routing.chords = params.get("routeChords");
    if (params.has("routeLead")) state.routing.lead = params.get("routeLead");
    if (params.has("routeAtmosphere")) state.routing.atmosphere = params.get("routeAtmosphere");
    if (params.has("seed")) state.seed = Number(params.get("seed")) || state.seed;

    return params.get("autoExport");
  }

  async function runAutoExport(autoExportStr) {
    const targets = autoExportStr.split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
    // Export lightweight artifacts first, then render heavy WAV last so progress is immediately visible
    targets.sort((a, b) => (a === "wav" ? 1 : b === "wav" ? -1 : 0));

    for (const kind of targets) {
      if (kind === "wav") {
        const blob = await engine.renderSongToWavBlob(state);
        Suite.triggerDownload(blob, slugify(state.song.title) + ".wav", "audio/wav");
      } else if (kind === "midi") {
        Suite.triggerDownload(Suite.exportMidiBlob(state), slugify(state.song.title) + ".mid", "audio/midi");
      } else if (kind === "md") {
        Suite.triggerDownload(Suite.exportLyricMarkdown(state), slugify(state.song.title) + "_lyrics.md", "text/markdown");
      } else if (kind === "lcx") {
        Suite.triggerDownload(Suite.buildLinguaCodexWorkflow(state), slugify(state.song.title) + ".lcx", "text/plain");
      } else if (kind === "json") {
        $("btnSaveJson").click();
      }
      await new Promise((r) => setTimeout(r, 700));
    }
  }

  function slugify(s) {
    return (s || "cantus").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function escapeAttr(str) {
    return escapeHtml(str).replace(/'/g, "&#39;");
  }

  document.addEventListener("DOMContentLoaded", () => {
    restoreProjectLocal();
    const autoExport = applyUrlParams();
    initSelects();
    $("meaningPrompt").value = state.prompt;
    $("registerSelect").value = state.register;
    $("structureSelect").value = state.structure;
    $("pronunciationSelect").value = state.pronunciationMode;
    $("voiceTypeSelect").value = state.voiceType;
    $("routeDrums").value = state.routing.drums || "blended";
    $("routeBass").value = state.routing.bass || "blended";
    $("routeChords").value = state.routing.chords || "blended";
    $("routeLead").value = state.routing.lead || "blended";
    $("routeAtmosphere").value = state.routing.atmosphere || "blended";

    const vocalClips = Suite.PRELOADED_VOCAL_CLIPS || {};
    const clipCount = Object.keys(vocalClips).length;
    if (clipCount > 0) {
      state.vocalPack = vocalClips;
      engine.setVocalPack(vocalClips);
      const badge = $("vocalPackBadge");
      if (badge) {
        badge.textContent = `Vocals: ${clipCount} Latin Lines`;
        badge.classList.remove("badge-gold");
        badge.classList.add("badge-emerald");
      }
    }

    recomputeBlueprint(false);
    composeLyrics();
    renderAll();
    wireEvents();
    root.requestAnimationFrame(animationLoop);

    if (autoExport) {
      setTimeout(() => {
        runAutoExport(autoExport).catch((err) => showToast("Auto-export error: " + err.message));
      }, 250);
    }
  });
})(window);
