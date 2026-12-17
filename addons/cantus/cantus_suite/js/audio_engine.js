/* ==========================================================================
   Cantus Codex — Deep Orchestral & Articulated Latin Vocal Audio Engine
   ========================================================================== */
(function (root) {
  "use strict";

  const Suite = (root.CantusSuite = root.CantusSuite || {});

  const TRACK_DEFS = [
    { id: "drums", name: "Drums & Timpani", latin: "Tympana", defaultVol: 0.84, defaultPan: 0.0, defaultRev: 0.26 },
    { id: "bass", name: "Sub & Contrabass", latin: "Gravis", defaultVol: 0.82, defaultPan: 0.0, defaultRev: 0.08 },
    { id: "chords", name: "Strings & Lyre", latin: "Harmonia", defaultVol: 0.72, defaultPan: -0.14, defaultRev: 0.48 },
    { id: "lead", name: "Brass & Lead", latin: "Melodia", defaultVol: 0.74, defaultPan: 0.16, defaultRev: 0.42 },
    { id: "vocal", name: "Lead Vocalist", latin: "Cantor Solus", defaultVol: 0.94, defaultPan: 0.0, defaultRev: 0.44 },
    { id: "choir", name: "SATB Choir", latin: "Chorus", defaultVol: 0.80, defaultPan: 0.0, defaultRev: 0.68 },
    { id: "atmosphere", name: "Atmosphere", latin: "Atmosphaera", defaultVol: 0.56, defaultPan: 0.0, defaultRev: 0.82 },
    { id: "sample", name: "Media Layer", latin: "Exemplum", defaultVol: 0.65, defaultPan: 0.0, defaultRev: 0.25 }
  ];

  // 4-Formant Vocal Tract Targets (F1, F2, F3, Singer's Formant F4)
  const VOWEL_FORMANTS = {
    a: [730, 1120, 2480, 3050],
    e: [510, 1880, 2560, 3100],
    i: [300, 2280, 2980, 3350],
    o: [480, 840, 2420, 2980],
    u: [320, 640, 2280, 2900]
  };

  const VOICE_PROFILES = {
    tenor: { octaveShift: 0, formantScale: 1.0, vibratoRate: 5.3 },
    soprano: { octaveShift: 12, formantScale: 1.14, vibratoRate: 5.6 },
    baritone: { octaveShift: -12, formantScale: 0.90, vibratoRate: 4.8 },
    alto: { octaveShift: 5, formantScale: 1.07, vibratoRate: 5.2 }
  };

  function midiToFreq(midi) {
    return 440 * Math.pow(2, (midi - 69) / 12);
  }

  function createNoiseBuffer(ctx, durationSec) {
    const len = Math.max(1, Math.floor(ctx.sampleRate * durationSec));
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < len; i++) {
      data[i] = Math.random() * 2 - 1;
    }
    return buf;
  }

  // Warm Cathedral / Concert Hall Impulse with 24ms Pre-Delay, Early Reflections & Air Damping
  function createReverbImpulse(ctx, seconds, decay) {
    const rate = ctx.sampleRate;
    const preDelaySamples = Math.floor(rate * 0.024);
    const length = Math.max(preDelaySamples + 1, Math.floor(rate * seconds));
    const impulse = ctx.createBuffer(2, length, rate);

    const earlyTaps = [0.015, 0.024, 0.036, 0.049, 0.064];
    for (let ch = 0; ch < 2; ch++) {
      const data = impulse.getChannelData(ch);
      earlyTaps.forEach((sec, idx) => {
        const pos = Math.min(length - 1, Math.floor((sec + (ch === 1 ? 0.004 : 0)) * rate));
        data[pos] += (ch === 0 ? 1 : -1) * (0.42 - idx * 0.06);
      });

      let lp = 0;
      for (let i = preDelaySamples; i < length; i++) {
        const progress = (i - preDelaySamples) / (length - preDelaySamples);
        const env = Math.pow(1 - progress, decay);
        const raw = (Math.random() * 2 - 1) * env;
        const dampAlpha = 0.38 * (1 - progress * 0.72);
        lp = lp + dampAlpha * (raw - lp);
        data[i] += lp * 0.85;
      }
    }
    return impulse;
  }

  // Organic Glottal PeriodicWave (Rosenberg-style harmonic rolloff)
  function createGlottalWave(ctx) {
    const harmonics = 28;
    const real = new Float32Array(harmonics + 1);
    const imag = new Float32Array(harmonics + 1);
    for (let n = 1; n <= harmonics; n++) {
      const amp = Math.pow(n, -1.35);
      imag[n] = amp;
      real[n] = amp * 0.18;
    }
    return ctx.createPeriodicWave(real, imag, { disableNormalization: false });
  }

  function makeDriveCurve(amount) {
    const k = Math.max(0, amount) * 28;
    const nSamples = 256;
    const curve = new Float32Array(nSamples);
    for (let i = 0; i < nSamples; i++) {
      const x = (i * 2) / nSamples - 1;
      curve[i] = k === 0 ? x : ((3 + k) * x * 20 * (Math.PI / 180)) / (Math.PI + k * Math.abs(x));
    }
    return curve;
  }

  // Build Mastering + Spatial Graph (Shared by Live AudioContext & OfflineAudioContext)
  function createSynthGraph(ctx, fxState, mixerState, masterVol) {
    const masterGain = ctx.createGain();
    masterGain.gain.value = masterVol !== undefined ? masterVol : 0.85;

    // 3-Band Cinematic Mastering EQ
    const eqLow = ctx.createBiquadFilter();
    eqLow.type = "lowshelf";
    eqLow.frequency.value = 82;
    eqLow.gain.value = 4.5;

    const eqMud = ctx.createBiquadFilter();
    eqMud.type = "peaking";
    eqMud.frequency.value = 360;
    eqMud.Q.value = 1.1;
    eqMud.gain.value = -1.8;

    const eqAir = ctx.createBiquadFilter();
    eqAir.type = "highshelf";
    eqAir.frequency.value = 6200;
    eqAir.gain.value = 2.5;

    const masterFilter = ctx.createBiquadFilter();
    masterFilter.type = "lowpass";
    masterFilter.frequency.value = fxState ? fxState.cutoff : 8200;
    masterFilter.Q.value = 0.65;

    const shaper = ctx.createWaveShaper();
    shaper.curve = makeDriveCurve(fxState ? fxState.warmth : 0.28);
    shaper.oversample = "2x";

    const compressor = ctx.createDynamicsCompressor();
    compressor.threshold.value = -14;
    compressor.knee.value = 16;
    compressor.ratio.value = 3.5;
    compressor.attack.value = 0.008;
    compressor.release.value = 0.18;

    let analyser = null;
    if (typeof ctx.createAnalyser === "function") {
      analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      analyser.smoothingTimeConstant = 0.78;
    }

    // Aux Cathedral Reverb (3.2s warm damped tail)
    const reverbNode = ctx.createConvolver();
    reverbNode.buffer = createReverbImpulse(ctx, 3.2, 2.5);
    const reverbGain = ctx.createGain();
    reverbGain.gain.value = fxState ? fxState.reverb * 0.68 : 0.38;
    reverbNode.connect(reverbGain);
    reverbGain.connect(masterFilter);

    // Aux Tempo-Synced Stereo Delay
    const delayNode = ctx.createDelay(2.0);
    delayNode.delayTime.value = 0.36;
    const delayFeedback = ctx.createGain();
    delayFeedback.gain.value = 0.30;
    const delayFilter = ctx.createBiquadFilter();
    delayFilter.type = "lowpass";
    delayFilter.frequency.value = 2800;
    const delayReturn = ctx.createGain();
    delayReturn.gain.value = fxState ? fxState.delay * 0.45 : 0.18;

    delayNode.connect(delayFilter);
    delayFilter.connect(delayFeedback);
    delayFeedback.connect(delayNode);
    delayFilter.connect(delayReturn);
    delayReturn.connect(masterFilter);

    // Master Chain
    masterFilter.connect(eqLow);
    eqLow.connect(eqMud);
    eqMud.connect(eqAir);
    eqAir.connect(shaper);
    shaper.connect(compressor);
    compressor.connect(masterGain);

    if (analyser) {
      masterGain.connect(analyser);
      analyser.connect(ctx.destination);
    } else {
      masterGain.connect(ctx.destination);
    }

    const noiseBuffer = createNoiseBuffer(ctx, 1.8);
    const glottalWave = createGlottalWave(ctx);

    // Vocal Presence EQ for Lead Vocalist
    const vocalPresenceFilter = ctx.createBiquadFilter();
    vocalPresenceFilter.type = "peaking";
    vocalPresenceFilter.frequency.value = 2900;
    vocalPresenceFilter.Q.value = 0.9;
    const presVal = fxState && fxState.vocalPresence !== undefined ? fxState.vocalPresence : 0.85;
    vocalPresenceFilter.gain.value = presVal * 4.5;

    // Track Channel Strips
    const strips = {};
    TRACK_DEFS.forEach((def) => {
      const m = (mixerState && mixerState[def.id]) || {};
      const input = ctx.createGain();
      const gain = ctx.createGain();
      const panner = typeof ctx.createStereoPanner === "function" ? ctx.createStereoPanner() : null;
      const revSend = ctx.createGain();
      const delSend = ctx.createGain();

      gain.gain.value = m.volume !== undefined ? m.volume : def.defaultVol;
      if (panner) panner.pan.value = m.pan !== undefined ? m.pan : def.defaultPan;
      revSend.gain.value = m.reverb !== undefined ? m.reverb : def.defaultRev;
      delSend.gain.value = def.id === "lead" || def.id === "vocal" ? 0.26 : def.id === "chords" ? 0.18 : 0.06;

      if (def.id === "vocal") {
        input.connect(vocalPresenceFilter);
        if (panner) {
          vocalPresenceFilter.connect(panner);
          panner.connect(gain);
        } else {
          vocalPresenceFilter.connect(gain);
        }
      } else if (panner) {
        input.connect(panner);
        panner.connect(gain);
      } else {
        input.connect(gain);
      }

      gain.connect(masterFilter);
      gain.connect(revSend);
      revSend.connect(reverbNode);
      gain.connect(delSend);
      delSend.connect(delayNode);

      strips[def.id] = { input, gain, panner, revSend, delSend, peak: 0 };
    });

    return {
      ctx,
      masterGain,
      masterFilter,
      vocalPresenceFilter,
      shaper,
      reverbGain,
      delayNode,
      delayReturn,
      analyser,
      noiseBuffer,
      glottalWave,
      strips
    };
  }

  // =========================================================================
  // INSTRUMENT VOICES (DEEP MULTI-LAYERED SYNTHESIS)
  // =========================================================================

  function triggerDrum(graph, kind, time, timbre, velocity, chordRootMidi) {
    const ctx = graph.ctx;
    const dest = graph.strips.drums.input;
    const vel = velocity || 0.9;

    if (kind === "kick") {
      // Layer 1: Deep Taiko / Sub-Boom
      const sub = ctx.createOscillator();
      const subG = ctx.createGain();
      sub.type = "sine";
      const startF = timbre === "trap_808" ? 130 : timbre === "tympana" || timbre === "orchestral" ? 98 : 145;
      const endF = timbre === "trap_808" ? 34 : 38;
      const dur = timbre === "trap_808" || timbre === "tympana" || timbre === "orchestral" ? 0.62 : 0.30;

      sub.frequency.setValueAtTime(startF, time);
      sub.frequency.exponentialRampToValueAtTime(endF, time + 0.11);
      subG.gain.setValueAtTime(0.001, time);
      subG.gain.linearRampToValueAtTime(0.85 * vel, time + 0.008);
      subG.gain.exponentialRampToValueAtTime(0.001, time + dur);
      sub.connect(subG);
      subG.connect(dest);
      sub.start(time);
      sub.stop(time + dur + 0.03);

      // Layer 2: Membrane Body Punch
      const punch = ctx.createOscillator();
      const punchG = ctx.createGain();
      punch.type = "triangle";
      punch.frequency.setValueAtTime(220, time);
      punch.frequency.exponentialRampToValueAtTime(95, time + 0.06);
      punchG.gain.setValueAtTime(0.45 * vel, time);
      punchG.gain.exponentialRampToValueAtTime(0.001, time + 0.11);
      punch.connect(punchG);
      punchG.connect(dest);
      punch.start(time);
      punch.stop(time + 0.13);

      // Layer 3: Tuned Timpani Resonance for orchestral/tympana kits
      if ((timbre === "orchestral" || timbre === "tympana") && chordRootMidi) {
        const timp = ctx.createOscillator();
        const timpG = ctx.createGain();
        timp.type = "triangle";
        const timpFreq = midiToFreq(chordRootMidi - 12);
        timp.frequency.setValueAtTime(timpFreq * 1.12, time);
        timp.frequency.exponentialRampToValueAtTime(timpFreq, time + 0.06);
        timpG.gain.setValueAtTime(0.001, time);
        timpG.gain.linearRampToValueAtTime(0.42 * vel, time + 0.012);
        timpG.gain.exponentialRampToValueAtTime(0.001, time + 0.72);
        timp.connect(timpG);
        timpG.connect(dest);
        timp.start(time);
        timp.stop(time + 0.75);
      }
    } else if (kind === "snare") {
      // Wire Rattle
      const noise = ctx.createBufferSource();
      noise.buffer = graph.noiseBuffer;
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.value = timbre === "lofi_kit" ? 1500 : 2400;
      bp.Q.value = 0.75;
      const ng = ctx.createGain();
      ng.gain.setValueAtTime(0.55 * vel, time);
      ng.gain.exponentialRampToValueAtTime(0.001, time + (timbre === "orchestral" ? 0.26 : 0.18));
      noise.connect(bp);
      bp.connect(ng);
      ng.connect(dest);
      noise.start(time);
      noise.stop(time + 0.28);

      // Drum Shell Body
      const osc = ctx.createOscillator();
      const og = ctx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(210, time);
      osc.frequency.exponentialRampToValueAtTime(102, time + 0.085);
      og.gain.setValueAtTime(0.45 * vel, time);
      og.gain.exponentialRampToValueAtTime(0.001, time + 0.14);
      osc.connect(og);
      og.connect(dest);
      osc.start(time);
      osc.stop(time + 0.15);
    } else if (kind === "hat") {
      const noise = ctx.createBufferSource();
      noise.buffer = graph.noiseBuffer;
      const hp = ctx.createBiquadFilter();
      hp.type = "highpass";
      hp.frequency.value = timbre === "lofi_kit" ? 5400 : 7800;
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.20 * vel, time);
      g.gain.exponentialRampToValueAtTime(0.001, time + 0.075);
      noise.connect(hp);
      hp.connect(g);
      g.connect(dest);
      noise.start(time);
      noise.stop(time + 0.09);
    } else if (kind === "perc") {
      // War Tom / Anvil / Frame Drum
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = timbre === "tribal" ? "sine" : "triangle";
      const baseF = timbre === "tribal" ? 290 : timbre === "orchestral" ? 180 : 410;
      osc.frequency.setValueAtTime(baseF * 1.35, time);
      osc.frequency.exponentialRampToValueAtTime(baseF * 0.72, time + 0.09);
      g.gain.setValueAtTime(0.32 * vel, time);
      g.gain.exponentialRampToValueAtTime(0.001, time + 0.20);
      osc.connect(g);
      g.connect(dest);
      osc.start(time);
      osc.stop(time + 0.22);
    }
  }

  // Cinematic Cymbal Crash & Sub-Drop on Major Section Transitions
  function triggerTransitionImpact(graph, time, chordRootMidi) {
    const ctx = graph.ctx;
    const dest = graph.strips.drums.input;

    const noise = ctx.createBufferSource();
    noise.buffer = graph.noiseBuffer;
    const hp = ctx.createBiquadFilter();
    hp.type = "highpass";
    hp.frequency.value = 3400;
    const cg = ctx.createGain();
    cg.gain.setValueAtTime(0.001, time);
    cg.gain.linearRampToValueAtTime(0.28, time + 0.04);
    cg.gain.exponentialRampToValueAtTime(0.001, time + 1.65);
    noise.connect(hp);
    hp.connect(cg);
    cg.connect(dest);
    noise.start(time);
    noise.stop(time + 1.7);

    if (chordRootMidi) {
      const drop = ctx.createOscillator();
      const dg = ctx.createGain();
      drop.type = "sine";
      const startF = midiToFreq(chordRootMidi - 12) * 1.5;
      drop.frequency.setValueAtTime(startF, time);
      drop.frequency.exponentialRampToValueAtTime(36, time + 0.9);
      dg.gain.setValueAtTime(0.001, time);
      dg.gain.linearRampToValueAtTime(0.55, time + 0.02);
      dg.gain.exponentialRampToValueAtTime(0.001, time + 1.1);
      drop.connect(dg);
      dg.connect(graph.strips.bass.input);
      drop.start(time);
      drop.stop(time + 1.15);
    }
  }

  function triggerBass(graph, midi, time, dur, timbre) {
    if (!midi) return;
    const ctx = graph.ctx;
    const dest = graph.strips.bass.input;
    const freq = midiToFreq(midi);
    const subDur = timbre === "sub_808" || timbre === "reese" ? Math.max(dur, 0.55) : dur;

    // Deep Mono Sub-Sine Foundation (38-65 Hz octave)
    const subOsc = ctx.createOscillator();
    const subG = ctx.createGain();
    subOsc.type = "sine";
    subOsc.frequency.setValueAtTime(timbre === "sub_808" ? freq * 1.15 : freq, time);
    if (timbre === "sub_808") {
      subOsc.frequency.exponentialRampToValueAtTime(freq, time + 0.045);
    }
    subG.gain.setValueAtTime(0.001, time);
    subG.gain.linearRampToValueAtTime(0.62, time + 0.014);
    subG.gain.exponentialRampToValueAtTime(0.001, time + subDur);
    subOsc.connect(subG);
    subG.connect(dest);
    subOsc.start(time);
    subOsc.stop(time + subDur + 0.04);

    // Rich Harmonic Upper Layer (Contrabass / Reese / Bowed Low Strings)
    const osc1 = ctx.createOscillator();
    const osc2 = ctx.createOscillator();
    const filter = ctx.createBiquadFilter();
    const g = ctx.createGain();

    if (timbre === "sub_808" || timbre === "warm_sub" || timbre === "organ_sub") {
      osc1.type = "triangle";
      osc2.type = "sine";
      osc2.frequency.setValueAtTime(freq * 2, time);
      filter.type = "lowpass";
      filter.frequency.value = 520;
    } else if (timbre === "upright") {
      osc1.type = "triangle";
      osc2.type = "sawtooth";
      osc2.detune.value = 5;
      filter.type = "lowpass";
      filter.frequency.setValueAtTime(920, time);
      filter.frequency.exponentialRampToValueAtTime(320, time + Math.min(dur, 0.35));
    } else {
      osc1.type = "sawtooth";
      osc2.type = "sawtooth";
      osc2.detune.value = timbre === "reese" ? 18 : 10;
      filter.type = "lowpass";
      filter.Q.value = 2.0;
      filter.frequency.setValueAtTime(1350, time);
      filter.frequency.exponentialRampToValueAtTime(310, time + Math.min(dur, 0.38));
    }

    osc1.frequency.setValueAtTime(freq, time);
    if (timbre !== "sub_808" && timbre !== "warm_sub" && timbre !== "organ_sub") {
      osc2.frequency.setValueAtTime(freq, time);
    }

    g.gain.setValueAtTime(0.001, time);
    g.gain.linearRampToValueAtTime(0.38, time + 0.018);
    g.gain.exponentialRampToValueAtTime(0.001, time + dur);

    osc1.connect(filter);
    osc2.connect(filter);
    filter.connect(g);
    g.connect(dest);

    osc1.start(time);
    osc2.start(time);
    osc1.stop(time + dur + 0.03);
    osc2.stop(time + dur + 0.03);
  }

  function triggerChord(graph, midiNotes, time, dur, timbre) {
    if (!midiNotes || !midiNotes.length) return;
    const ctx = graph.ctx;
    const dest = graph.strips.chords.input;

    const isPlucked = timbre === "lyre" || timbre === "nylon_guitar" || timbre === "harpsichord" || timbre === "marimba";
    const isLush = timbre === "strings" || timbre === "synth_pad" || timbre === "organ";

    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    if (isLush) {
      filter.Q.value = 1.2;
      filter.frequency.setValueAtTime(900, time);
      filter.frequency.linearRampToValueAtTime(3200, time + Math.min(0.45, dur * 0.4));
      filter.frequency.exponentialRampToValueAtTime(1600, time + dur);
    } else if (isPlucked) {
      filter.frequency.setValueAtTime(4800, time);
      filter.frequency.exponentialRampToValueAtTime(1100, time + Math.min(dur, 0.5));
    } else {
      filter.frequency.value = 2800;
    }

    const masterG = ctx.createGain();
    const attack = isLush ? 0.14 : 0.008;
    const peak = (isLush ? 0.28 : 0.25) / Math.sqrt(midiNotes.length);

    masterG.gain.setValueAtTime(0.001, time);
    masterG.gain.linearRampToValueAtTime(peak, time + attack);
    masterG.gain.exponentialRampToValueAtTime(0.001, time + dur);

    filter.connect(masterG);
    masterG.connect(dest);

    midiNotes.forEach((m, idx) => {
      const unisonOffsets = isLush ? [-11, 0, 11] : [0, 4];
      const baseNote = m + 12;
      unisonOffsets.forEach((det, uIdx) => {
        const osc = ctx.createOscillator();
        if (timbre === "organ") osc.type = uIdx === 1 ? "triangle" : "sine";
        else if (timbre === "lyre" || timbre === "nylon_guitar" || timbre === "rhodes") osc.type = "triangle";
        else if (timbre === "harpsichord" || timbre === "guitar_dist") osc.type = "sawtooth";
        else osc.type = uIdx === 1 ? "sawtooth" : "triangle";

        // Add subtle octave shimmer on outer note
        const oct = isLush && idx === midiNotes.length - 1 && uIdx === 2 ? 12 : 0;
        osc.frequency.setValueAtTime(midiToFreq(baseNote + oct), time);
        osc.detune.value = det + (idx - 1) * 3;
        osc.connect(filter);
        osc.start(time);
        osc.stop(time + dur + 0.05);
      });
    });
  }

  function triggerLead(graph, midi, time, dur, timbre) {
    if (!midi) return;
    const ctx = graph.ctx;
    const dest = graph.strips.lead.input;
    const freq = midiToFreq(midi);

    const osc1 = ctx.createOscillator();
    const osc2 = ctx.createOscillator();
    const filter = ctx.createBiquadFilter();
    const g = ctx.createGain();

    if (timbre === "bell" || timbre === "marimba") {
      osc1.type = "sine";
      osc2.type = "triangle";
      osc1.frequency.setValueAtTime(freq, time);
      osc2.frequency.setValueAtTime(freq * (timbre === "bell" ? 2.0 : 1.0), time);
      filter.type = "lowpass";
      filter.frequency.value = 5400;
    } else if (timbre === "flute") {
      osc1.type = "sine";
      osc2.type = "triangle";
      osc1.frequency.setValueAtTime(freq, time);
      osc2.frequency.setValueAtTime(freq, time);
      filter.type = "lowpass";
      filter.frequency.value = 2800;
    } else {
      // Rich Cinematic French Horn / Brass Ensemble
      osc1.type = "sawtooth";
      osc2.type = "sawtooth";
      osc1.frequency.setValueAtTime(freq, time);
      osc2.frequency.setValueAtTime(freq * 0.5, time); // warm sub-horn octave
      osc1.detune.value = 6;
      filter.type = "lowpass";
      filter.Q.value = 1.6;
      filter.frequency.setValueAtTime(420, time);
      filter.frequency.exponentialRampToValueAtTime(2900, time + Math.min(0.14, dur * 0.45));
      filter.frequency.exponentialRampToValueAtTime(1400, time + dur);
    }

    // Gentle expressive vibrato on sustained leads
    if (dur > 0.25) {
      const vib = ctx.createOscillator();
      const vibG = ctx.createGain();
      vib.frequency.value = 5.1;
      vibG.gain.setValueAtTime(0, time);
      vibG.gain.linearRampToValueAtTime(9, time + 0.14);
      vib.connect(vibG);
      vibG.connect(osc1.detune);
      vib.start(time);
      vib.stop(time + dur + 0.04);
    }

    const g2 = ctx.createGain();
    g2.gain.value = 0.42;

    g.gain.setValueAtTime(0.001, time);
    g.gain.linearRampToValueAtTime(0.30, time + (timbre === "flute" || timbre === "brass" ? 0.055 : 0.015));
    g.gain.exponentialRampToValueAtTime(0.001, time + dur);

    osc1.connect(filter);
    osc2.connect(g2);
    g2.connect(filter);
    filter.connect(g);
    g.connect(dest);

    osc1.start(time);
    osc2.start(time);
    osc1.stop(time + dur + 0.05);
    osc2.stop(time + dur + 0.05);
  }

  // =========================================================================
  // ARTICULATED LATIN LEAD VOCALIST (Cantor Solus)
  // =========================================================================

  function triggerConsonantBurst(graph, dest, type, time, intensity) {
    if (!type) return;
    const ctx = graph.ctx;
    const ch = type.charAt(0);
    const noise = ctx.createBufferSource();
    noise.buffer = graph.noiseBuffer;
    const filt = ctx.createBiquadFilter();
    const g = ctx.createGain();

    let dur = 0.04;
    if (ch === "s" || ch === "x") {
      filt.type = "highpass";
      filt.frequency.value = 4800;
      dur = 0.065;
      g.gain.setValueAtTime(0.001, time);
      g.gain.linearRampToValueAtTime(0.11 * intensity, time + 0.015);
      g.gain.exponentialRampToValueAtTime(0.001, time + dur);
    } else if (ch === "f" || ch === "h") {
      filt.type = "bandpass";
      filt.frequency.value = 2600;
      filt.Q.value = 1.1;
      dur = 0.055;
      g.gain.setValueAtTime(0.001, time);
      g.gain.linearRampToValueAtTime(0.09 * intensity, time + 0.012);
      g.gain.exponentialRampToValueAtTime(0.001, time + dur);
    } else if (ch === "k" || ch === "t" || ch === "p" || ch === "q") {
      filt.type = "bandpass";
      filt.frequency.value = ch === "k" ? 1800 : ch === "t" ? 3600 : 1200;
      filt.Q.value = 1.8;
      dur = 0.028;
      g.gain.setValueAtTime(0.14 * intensity, time);
      g.gain.exponentialRampToValueAtTime(0.001, time + dur);
    } else {
      filt.type = "lowpass";
      filt.frequency.value = 650;
      dur = 0.032;
      g.gain.setValueAtTime(0.07 * intensity, time);
      g.gain.exponentialRampToValueAtTime(0.001, time + dur);
    }

    noise.connect(filt);
    filt.connect(g);
    g.connect(dest);
    noise.start(time);
    noise.stop(time + dur + 0.01);
  }

  function triggerLatinSyllable(graph, midi, syllable, time, dur, voiceType, sectionIntensity) {
    if (!midi) return;
    const ctx = graph.ctx;
    const dest = graph.strips.vocal.input;
    const profile = VOICE_PROFILES[voiceType] || VOICE_PROFILES.tenor;
    const freq = midiToFreq(midi + profile.octaveShift);
    const vowel = (syllable && syllable.vowel) || "a";
    const glideVowel = syllable && syllable.glideVowel;
    const formantsStart = VOWEL_FORMANTS[vowel] || VOWEL_FORMANTS.a;
    const formantsEnd = glideVowel ? VOWEL_FORMANTS[glideVowel] || formantsStart : formantsStart;

    // Onset & Coda consonant articulation
    if (syllable && syllable.onset) {
      triggerConsonantBurst(graph, dest, syllable.onset, Math.max(0, time - 0.022), 1.0);
    }
    if (syllable && syllable.coda) {
      triggerConsonantBurst(graph, dest, syllable.coda, time + Math.max(0.04, dur - 0.045), 0.75);
    }

    // Glottal Source Envelope
    const sourceBus = ctx.createGain();
    const peak = 0.58 * (0.85 + (sectionIntensity || 0.85) * 0.25);
    const atk = syllable && syllable.stressed ? 0.045 : 0.065;
    sourceBus.gain.setValueAtTime(0.001, time);
    sourceBus.gain.linearRampToValueAtTime(peak, time + Math.min(atk, dur * 0.3));
    sourceBus.gain.linearRampToValueAtTime(peak * 0.88, time + dur * 0.76);
    sourceBus.gain.exponentialRampToValueAtTime(0.001, time + dur);

    // Organic Glottal Oscillators (Main + Warm Sub-Chest + Subtle Double)
    const osc1 = ctx.createOscillator();
    osc1.setPeriodicWave(graph.glottalWave);
    const scoopStart = syllable && syllable.stressed ? freq * 0.968 : freq * 0.985;
    osc1.frequency.setValueAtTime(scoopStart, time);
    osc1.frequency.exponentialRampToValueAtTime(freq, time + Math.min(0.055, dur * 0.3));

    const osc2 = ctx.createOscillator();
    osc2.setPeriodicWave(graph.glottalWave);
    osc2.frequency.setValueAtTime(freq, time);
    osc2.detune.value = 6;

    // Delayed Vibrato (LFO fades in after 130ms)
    if (dur > 0.22) {
      const vib = ctx.createOscillator();
      const vibG = ctx.createGain();
      vib.frequency.value = profile.vibratoRate;
      vibG.gain.setValueAtTime(0, time);
      vibG.gain.linearRampToValueAtTime(16, time + 0.14);
      vib.connect(vibG);
      vibG.connect(osc1.detune);
      vibG.connect(osc2.detune);
      vib.start(time);
      vib.stop(time + dur + 0.04);
    }

    const g1 = ctx.createGain();
    g1.gain.value = 0.72;
    const g2 = ctx.createGain();
    g2.gain.value = 0.35;
    osc1.connect(g1);
    osc2.connect(g2);
    g1.connect(sourceBus);
    g2.connect(sourceBus);

    // Subtle Breath Aspiration Layer for vocal realism
    const breath = ctx.createBufferSource();
    breath.buffer = graph.noiseBuffer;
    const breathFilt = ctx.createBiquadFilter();
    breathFilt.type = "bandpass";
    breathFilt.frequency.value = 2200;
    breathFilt.Q.value = 0.9;
    const breathG = ctx.createGain();
    breathG.gain.value = 0.055;
    breath.connect(breathFilt);
    breathFilt.connect(breathG);
    breathG.connect(sourceBus);

    // 4-Formant Parallel Vocal Tract with Diphthong Glide & Gain Compensation
    const formantWeights = [1.25, 0.82, 0.48, 0.38];
    const formantQs = [5.2, 7.5, 9.5, 10.5];
    formantsStart.forEach((fStart, idx) => {
      const fEnd = formantsEnd[idx] || fStart;
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(fStart * profile.formantScale, time);
      if (fEnd !== fStart) {
        bp.frequency.exponentialRampToValueAtTime(fEnd * profile.formantScale, time + dur * 0.85);
      }
      bp.Q.value = formantQs[idx];

      const fg = ctx.createGain();
      fg.gain.value = formantWeights[idx] * 2.2;
      sourceBus.connect(bp);
      bp.connect(fg);
      fg.connect(dest);
    });

    osc1.start(time);
    osc2.start(time);
    breath.start(time);
    osc1.stop(time + dur + 0.05);
    osc2.stop(time + dur + 0.05);
    breath.stop(time + dur + 0.05);
  }

  // 4-Part SATB Cathedral Choir Harmony
  function triggerChoirHarmony(graph, chordNotes, vowel, time, dur, timbre, blend) {
    if (!chordNotes || !chordNotes.length) return;
    const ctx = graph.ctx;
    const dest = graph.strips.choir.input;
    const formants = VOWEL_FORMANTS[vowel] || VOWEL_FORMANTS.a;

    // 4 voiced choir parts: Bass, Tenor, Alto, Soprano
    const voices = [
      chordNotes[0],
      chordNotes[1] ? chordNotes[1] + 12 : chordNotes[0] + 7,
      chordNotes[2] ? chordNotes[2] + 12 : chordNotes[0] + 12,
      chordNotes[0] + 24
    ];

    const bus = ctx.createGain();
    const peak = 0.28 * (blend !== undefined ? Math.max(0.3, blend) : 0.8);
    bus.gain.setValueAtTime(0.001, time);
    bus.gain.linearRampToValueAtTime(peak, time + Math.min(0.18, dur * 0.35));
    bus.gain.linearRampToValueAtTime(peak * 0.85, time + dur * 0.78);
    bus.gain.exponentialRampToValueAtTime(0.001, time + dur);

    formants.slice(0, 3).forEach((fFreq, idx) => {
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(fFreq, time);
      bp.Q.value = idx === 0 ? 5.0 : 7.5;
      const fg = ctx.createGain();
      fg.gain.value = (idx === 0 ? 1.15 : idx === 1 ? 0.7 : 0.4) * 1.8;
      bus.connect(bp);
      bp.connect(fg);
      fg.connect(dest);
    });

    voices.forEach((m, vIdx) => {
      [-7, 7].forEach((det) => {
        const osc = ctx.createOscillator();
        osc.setPeriodicWave(graph.glottalWave);
        osc.frequency.setValueAtTime(midiToFreq(m), time);
        osc.detune.value = det + (vIdx - 1.5) * 3;
        const vg = ctx.createGain();
        vg.gain.value = 0.22;
        osc.connect(vg);
        vg.connect(bus);
        osc.start(time);
        osc.stop(time + dur + 0.06);
      });
    });
  }

  function triggerAtmosphere(graph, chordNotes, time, dur, timbre) {
    if (!chordNotes || !chordNotes.length) return;
    const ctx = graph.ctx;
    const dest = graph.strips.atmosphere.input;
    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = timbre === "dark_drone" ? 880 : 1900;

    const g = ctx.createGain();
    g.gain.setValueAtTime(0.001, time);
    g.gain.linearRampToValueAtTime(0.16, time + dur * 0.35);
    g.gain.exponentialRampToValueAtTime(0.001, time + dur);

    filter.connect(g);
    g.connect(dest);

    [chordNotes[0], chordNotes[0] + 12, chordNotes[chordNotes.length - 1] + 24].forEach((m, i) => {
      const osc = ctx.createOscillator();
      osc.type = i === 1 ? "triangle" : "sine";
      osc.frequency.setValueAtTime(midiToFreq(m), time);
      osc.detune.value = (i - 1) * 7;
      osc.connect(filter);
      osc.start(time);
      osc.stop(time + dur + 0.05);
    });
  }

  // Spiccato Classical String Ostinato & Plucked Lyre/Harpsichord Arpeggios
  function triggerOstinato(graph, chordNotes, stepInBar, time, dur, isArp, velScale) {
    if (!chordNotes || !chordNotes.length) return;
    const ctx = graph.ctx;
    const dest = graph.strips.chords.input;
    const arpPattern = [0, 1, 2, 1, 0, 2, 1, 2];
    const noteIdx = arpPattern[Math.floor(stepInBar / 2) % arpPattern.length] % chordNotes.length;
    const midi = chordNotes[noteIdx] + (isArp ? 24 : 12);

    const osc = ctx.createOscillator();
    const filt = ctx.createBiquadFilter();
    const g = ctx.createGain();

    osc.type = isArp ? "triangle" : "sawtooth";
    osc.frequency.setValueAtTime(midiToFreq(midi), time);
    filt.type = "lowpass";
    filt.frequency.setValueAtTime(isArp ? 3800 : 2200, time);
    filt.frequency.exponentialRampToValueAtTime(isArp ? 1100 : 750, time + dur);

    const peak = (isArp ? 0.14 : 0.12) * (velScale || 1.0);
    g.gain.setValueAtTime(0.001, time);
    g.gain.linearRampToValueAtTime(peak, time + 0.008);
    g.gain.exponentialRampToValueAtTime(0.001, time + dur);

    osc.connect(filt);
    filt.connect(g);
    g.connect(dest);
    osc.start(time);
    osc.stop(time + dur + 0.03);
  }

  // Crescendo Timpani/Snare Riser on Final Bar of Pre-Chorus / Bridge
  function triggerRiser(graph, time, sixteenthSec) {
    const ctx = graph.ctx;
    const dest = graph.strips.drums.input;
    for (let i = 0; i < 16; i++) {
      const hitTime = time + i * sixteenthSec;
      const vel = 0.25 + (i / 15) * 0.72;
      triggerDrum(graph, i % 2 === 0 ? "perc" : "snare", hitTime, "orchestral", vel);
    }
    const noise = ctx.createBufferSource();
    noise.buffer = graph.noiseBuffer;
    const bp = ctx.createBiquadFilter();
    bp.type = "bandpass";
    bp.frequency.setValueAtTime(400, time);
    bp.frequency.exponentialRampToValueAtTime(3400, time + sixteenthSec * 15.5);
    const ng = ctx.createGain();
    ng.gain.setValueAtTime(0.001, time);
    ng.gain.exponentialRampToValueAtTime(0.24, time + sixteenthSec * 15.2);
    ng.gain.exponentialRampToValueAtTime(0.001, time + sixteenthSec * 16.0);
    noise.connect(bp);
    bp.connect(ng);
    ng.connect(dest);
    noise.start(time);
    noise.stop(time + sixteenthSec * 16.1);
  }

  // Real Human-Voice Vocal Clip Scheduler with Stereo Cathedral Doubling
  function triggerRealVocalClip(graph, buffer, time, maxDurSec) {
    if (!buffer) return;
    const ctx = graph.ctx;
    const dest = graph.strips.vocal.input;

    const fitRate = buffer.duration > maxDurSec ? Math.min(1.16, buffer.duration / Math.max(0.5, maxDurSec)) : 1.0;
    const playDur = buffer.duration / fitRate;

    // Dry Center Heroic Lead
    const srcC = ctx.createBufferSource();
    srcC.buffer = buffer;
    srcC.playbackRate.value = fitRate;
    const gC = ctx.createGain();
    gC.gain.setValueAtTime(1.18, time);
    srcC.connect(gC);
    gC.connect(dest);
    srcC.start(time);

    // Stereo Left/Right Micro-Delayed Cathedral Ensemble Doubles (±14ms)
    if (typeof ctx.createStereoPanner === "function") {
      [-0.45, 0.45].forEach((panVal, idx) => {
        const srcD = ctx.createBufferSource();
        srcD.buffer = buffer;
        srcD.playbackRate.value = fitRate * (idx === 0 ? 0.997 : 1.003);
        const delay = ctx.createDelay(0.1);
        delay.delayTime.value = idx === 0 ? 0.012 : 0.017;
        const pan = ctx.createStereoPanner();
        pan.pan.value = panVal;
        const gD = ctx.createGain();
        gD.gain.value = 0.28;
        srcD.connect(delay);
        delay.connect(pan);
        pan.connect(gD);
        gD.connect(dest);
        srcD.start(time);
      });
    }
    return playDur;
  }

  function base64ToArrayBuffer(b64) {
    const binStr = atob(b64);
    const len = binStr.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) bytes[i] = binStr.charCodeAt(i);
    return bytes.buffer;
  }

  function decodePcmWavFast(ctx, ab) {
    try {
      const view = new DataView(ab);
      if (ab.byteLength < 44) return null;
      const riff = String.fromCharCode(view.getUint8(0), view.getUint8(1), view.getUint8(2), view.getUint8(3));
      const wave = String.fromCharCode(view.getUint8(8), view.getUint8(9), view.getUint8(10), view.getUint8(11));
      if (riff !== "RIFF" || wave !== "WAVE") return null;
      const channels = view.getUint16(22, true);
      const sampleRate = view.getUint32(24, true);
      const bits = view.getUint16(34, true);
      if (bits !== 16 || channels < 1 || sampleRate < 8000) return null;
      const dataOffset = 44;
      const numFrames = Math.floor((ab.byteLength - dataOffset) / (2 * channels));
      const audioBuf = ctx.createBuffer(channels, numFrames, sampleRate);
      for (let ch = 0; ch < channels; ch++) {
        const out = audioBuf.getChannelData(ch);
        for (let i = 0; i < numFrames; i++) {
          out[i] = view.getInt16(dataOffset + (i * channels + ch) * 2, true) / 32768;
        }
      }
      return audioBuf;
    } catch (_) {
      return null;
    }
  }

  async function decodeVocalPack(ctx, base64Map) {
    const decoded = {};
    if (!base64Map) return decoded;
    const entries = Object.entries(base64Map);
    for (const [key, b64] of entries) {
      if (!b64) continue;
      try {
        const ab = base64ToArrayBuffer(b64);
        const fast = decodePcmWavFast(ctx, ab);
        decoded[key] = fast || (await ctx.decodeAudioData(ab));
      } catch (_) {}
    }
    return decoded;
  }

  // =========================================================================
  // REAL-TIME ENGINE & OFFLINE NORMALIZED WAV RENDERER
  // =========================================================================

  class AudioEngine {
    constructor() {
      this.ctx = null;
      this.graph = null;
      this.isPlaying = false;
      this.loopMode = "song";
      this.timerId = null;
      this.nextStepTime = 0;
      this.currentStepGlobal = 0;
      this.sampleSource = null;

      this.stateProvider = null;
      this.onTickCallback = null;
      this.onStopCallback = null;

      this.mixer = {};
      TRACK_DEFS.forEach((d) => {
        this.mixer[d.id] = {
          volume: d.defaultVol,
          pan: d.defaultPan,
          reverb: d.defaultRev,
          mute: false,
          solo: false
        };
      });
      this.masterVolume = 0.88;
      this.vocalPackBase64 = null;
      this.liveVocalBuffers = {};
    }

    setVocalPack(base64Map) {
      this.vocalPackBase64 = base64Map || {};
      if (this.ctx) {
        decodeVocalPack(this.ctx, this.vocalPackBase64).then((bufs) => {
          this.liveVocalBuffers = bufs;
        });
      }
    }

    ensureContext(fxState) {
      if (!this.ctx) {
        const AudioCtx = root.AudioContext || root.webkitAudioContext;
        this.ctx = new AudioCtx();
        this.graph = createSynthGraph(this.ctx, fxState, this.mixer, this.masterVolume);
        this.applyMixerGains();
        if (this.vocalPackBase64 && Object.keys(this.vocalPackBase64).length) {
          decodeVocalPack(this.ctx, this.vocalPackBase64).then((bufs) => {
            this.liveVocalBuffers = bufs;
          });
        }
      }
      if (this.ctx.state === "suspended") {
        this.ctx.resume();
      }
      return this.ctx;
    }

    setStateProvider(fn) {
      this.stateProvider = fn;
    }

    setCallbacks(onTick, onStop) {
      this.onTickCallback = onTick;
      this.onStopCallback = onStop;
    }

    updateMasterVolume(val) {
      this.masterVolume = Number(val);
      if (this.graph) {
        this.graph.masterGain.gain.setTargetAtTime(this.masterVolume, this.ctx.currentTime, 0.02);
      }
    }

    updateFX(fx, bpm) {
      if (!this.graph || !this.ctx) return;
      const now = this.ctx.currentTime;
      this.graph.reverbGain.gain.setTargetAtTime(fx.reverb * 0.68, now, 0.03);
      this.graph.delayReturn.gain.setTargetAtTime(fx.delay * 0.45, now, 0.03);
      this.graph.masterFilter.frequency.setTargetAtTime(fx.cutoff, now, 0.03);
      this.graph.shaper.curve = makeDriveCurve(fx.warmth);
      if (fx.vocalPresence !== undefined && this.graph.vocalPresenceFilter) {
        this.graph.vocalPresenceFilter.gain.setTargetAtTime(fx.vocalPresence * 4.5, now, 0.03);
      }
      if (bpm) {
        const eighthSec = 60 / bpm / 2;
        this.graph.delayNode.delayTime.setTargetAtTime(Math.min(1.5, eighthSec * 1.5), now, 0.05);
      }
    }

    setTrackParam(trackId, key, value) {
      if (!this.mixer[trackId]) return;
      this.mixer[trackId][key] = value;
      this.applyMixerGains();
    }

    applyMixerGains() {
      if (!this.graph || !this.ctx) return;
      const now = this.ctx.currentTime;
      const anySolo = Object.values(this.mixer).some((t) => t.solo);
      TRACK_DEFS.forEach((def) => {
        const m = this.mixer[def.id];
        const strip = this.graph.strips[def.id];
        if (!strip) return;
        const audible = !m.mute && (!anySolo || m.solo);
        strip.gain.gain.setTargetAtTime(audible ? m.volume : 0, now, 0.02);
        if (strip.panner) strip.panner.pan.setTargetAtTime(m.pan, now, 0.02);
        strip.revSend.gain.setTargetAtTime(m.reverb, now, 0.02);
      });
    }

    getAnalyserData(targetArray) {
      if (!this.graph || !this.graph.analyser) return false;
      this.graph.analyser.getByteFrequencyData(targetArray);
      return true;
    }

    previewChord(midiNotes, timbre, fxState) {
      this.ensureContext(fxState);
      triggerChord(this.graph, midiNotes, this.ctx.currentTime + 0.01, 0.85, timbre || "strings");
    }

    start(startStepGlobal) {
      const state = this.stateProvider ? this.stateProvider() : null;
      if (!state) return;
      this.ensureContext(state.blueprint.fx);
      this.updateFX(state.blueprint.fx, state.blueprint.bpm);

      if (this.isPlaying) this.stop();
      this.isPlaying = true;
      this.currentStepGlobal = startStepGlobal || 0;
      this.nextStepTime = this.ctx.currentTime + 0.05;

      if (state.layerMediaAudio && state.mediaAudioBuffer) {
        try {
          this.sampleSource = this.ctx.createBufferSource();
          this.sampleSource.buffer = state.mediaAudioBuffer;
          this.sampleSource.loop = true;
          this.sampleSource.connect(this.graph.strips.sample.input);
          this.sampleSource.start(this.nextStepTime);
        } catch (_) {}
      }

      this.timerId = root.setInterval(() => this._scheduler(), 25);
    }

    pause() {
      this.isPlaying = false;
      if (this.timerId) {
        clearInterval(this.timerId);
        this.timerId = null;
      }
      if (this.sampleSource) {
        try {
          this.sampleSource.stop();
        } catch (_) {}
        this.sampleSource = null;
      }
    }

    stop() {
      this.pause();
      this.currentStepGlobal = 0;
      if (this.onStopCallback) this.onStopCallback();
    }

    _scheduler() {
      if (!this.isPlaying || !this.stateProvider) return;
      const state = this.stateProvider();
      const bp = state.blueprint;
      const song = state.song;
      const totalBars = (song && song.totalBars) || 4;
      const totalSteps = totalBars * 16;

      while (this.nextStepTime < this.ctx.currentTime + 0.12) {
        const stepInSong = this.currentStepGlobal % totalSteps;
        const barIdx = Math.floor(stepInSong / 16);
        const stepInBar = stepInSong % 16;

        let activeSection = song.sections[0];
        let sectionBarOffset = 0;
        for (const sec of song.sections) {
          const sStart = sec.startBar - 1;
          if (barIdx >= sStart && barIdx < sStart + sec.bars) {
            activeSection = sec;
            sectionBarOffset = barIdx - sStart;
            break;
          }
        }

        if (this.loopMode === "section" && state.selectedSectionId) {
          const sel = song.sections.find((s) => s.id === state.selectedSectionId);
          if (sel) {
            const sStartStep = (sel.startBar - 1) * 16;
            const sLenSteps = sel.bars * 16;
            const rel = (this.currentStepGlobal - sStartStep + sLenSteps * 100) % sLenSteps;
            scheduleMusicStep(this.graph, state, sStartStep + rel, this.nextStepTime, true, this.liveVocalBuffers);
          } else {
            scheduleMusicStep(this.graph, state, stepInSong, this.nextStepTime, true, this.liveVocalBuffers);
          }
        } else {
          scheduleMusicStep(this.graph, state, stepInSong, this.nextStepTime, true, this.liveVocalBuffers);
        }

        const sixteenthSec = 60 / bp.bpm / 4;
        const swingOffset = stepInBar % 2 === 0 ? bp.swing * sixteenthSec * 0.45 : -bp.swing * sixteenthSec * 0.45;
        this.nextStepTime += sixteenthSec + swingOffset;
        this.currentStepGlobal++;

        TRACK_DEFS.forEach((d) => {
          if (this.graph.strips[d.id]) {
            this.graph.strips[d.id].peak *= 0.88;
          }
        });

        if (this.onTickCallback) {
          this.onTickCallback({
            bar: barIdx + 1,
            beat: Math.floor(stepInBar / 4) + 1,
            step: stepInBar + 1,
            stepInBar,
            barInCycle: barIdx % 4,
            section: activeSection,
            sectionBarOffset,
            peaks: Object.fromEntries(
              TRACK_DEFS.map((d) => [d.id, this.graph.strips[d.id] ? this.graph.strips[d.id].peak : 0])
            )
          });
        }
      }
    }

    async renderSongToWavBlob(state) {
      const bp = state.blueprint;
      const totalBars = (state.song && state.song.totalBars) || 4;
      const totalSteps = totalBars * 16;
      const sixteenthSec = 60 / bp.bpm / 4;
      const tailSec = 3.2;
      const totalDuration = totalSteps * sixteenthSec + tailSec;
      const sampleRate = 44100;

      const OfflineCtx = root.OfflineAudioContext || root.webkitOfflineAudioContext;
      const offCtx = new OfflineCtx(2, Math.ceil(totalDuration * sampleRate), sampleRate);
      const graph = createSynthGraph(offCtx, bp.fx, this.mixer, this.masterVolume);
      graph.delayNode.delayTime.value = Math.min(1.5, (60 / bp.bpm / 2) * 1.5);

      const vocalMap = state.vocalPack || this.vocalPackBase64 || {};
      const decodedVocals = await decodeVocalPack(offCtx, vocalMap);

      const anySolo = Object.values(this.mixer).some((t) => t.solo);
      TRACK_DEFS.forEach((def) => {
        const m = this.mixer[def.id];
        const audible = !m.mute && (!anySolo || m.solo);
        graph.strips[def.id].gain.gain.value = audible ? m.volume : 0;
      });

      if (state.layerMediaAudio && state.mediaAudioBuffer) {
        const src = offCtx.createBufferSource();
        src.buffer = state.mediaAudioBuffer;
        src.loop = true;
        src.connect(graph.strips.sample.input);
        src.start(0);
        src.stop(totalSteps * sixteenthSec);
      }

      let t = 0.03;
      for (let step = 0; step < totalSteps; step++) {
        scheduleMusicStep(graph, state, step, t, false, decodedVocals);
        const stepInBar = step % 16;
        const swingOffset = stepInBar % 2 === 0 ? bp.swing * sixteenthSec * 0.45 : -bp.swing * sixteenthSec * 0.45;
        t += sixteenthSec + swingOffset;
      }

      const renderedBuffer = await offCtx.startRendering();

      // Linear Peak Normalization to -1.0 dBFS (0.89)
      let maxPeak = 0;
      for (let ch = 0; ch < renderedBuffer.numberOfChannels; ch++) {
        const data = renderedBuffer.getChannelData(ch);
        for (let i = 0; i < data.length; i++) {
          const a = Math.abs(data[i]);
          if (a > maxPeak) maxPeak = a;
        }
      }
      if (maxPeak > 0.001) {
        const gainNorm = 0.89 / maxPeak;
        for (let ch = 0; ch < renderedBuffer.numberOfChannels; ch++) {
          const data = renderedBuffer.getChannelData(ch);
          for (let i = 0; i < data.length; i++) {
            data[i] *= gainNorm;
          }
        }
      }

      return Suite.encodeWavFromAudioBuffer(renderedBuffer);
    }
  }

  function scheduleMusicStep(graph, state, stepInSong, time, updatePeaks, vocalBuffers) {
    const bp = state.blueprint;
    const song = state.song;
    const barIdx = Math.floor(stepInSong / 16);
    const stepInBar = stepInSong % 16;
    const sixteenthSec = 60 / bp.bpm / 4;

    let activeSection = song.sections[0];
    let secIntensity = 0.85;
    let relBar = 0;
    for (const sec of song.sections) {
      const sStart = sec.startBar - 1;
      if (barIdx >= sStart && barIdx < sStart + sec.bars) {
        activeSection = sec;
        secIntensity = sec.intensity || 0.85;
        relBar = barIdx - sStart;
        break;
      }
    }

    const secChords = (bp.sectionChords && bp.sectionChords[activeSection.id]) || bp.chords;
    const secMelodies = (bp.sectionMelodies && bp.sectionMelodies[activeSection.id]) || bp.melodyBars;
    const secBasses = (bp.sectionBasses && bp.sectionBasses[activeSection.id]) || bp.bassBars;
    const barInSec = relBar % secChords.length;

    const chord = secChords[barInSec];
    const timbres = state.trackTimbres || bp.timbres;
    const isIntroOrOutro = activeSection.id === "intro" || activeSection.id === "outro";
    const isBridgeBreakdown = activeSection.id === "bridge" && relBar < 4;

    const lineIdx = Math.floor(relBar / 2) % activeSection.lines.length;
    const line = activeSection.lines[lineIdx];
    const vocalKey = `${activeSection.id}_${lineIdx}`;
    const hasRealVocal = Boolean(vocalBuffers && vocalBuffers[vocalKey]);
    const duckScale = hasRealVocal ? 0.84 : 1.0;

    // Transition Impact on Bar 1 of Chorus / Bridge / Final Chorus
    if (
      stepInBar === 0 &&
      relBar === 0 &&
      (activeSection.id === "chorus" || activeSection.id === "bridge" || activeSection.id === "chorus2")
    ) {
      triggerTransitionImpact(graph, time, chord.midiNotes[0]);
    }

    // Crescendo Riser on final bar of Pre-Chorus or Bridge
    if (
      stepInBar === 0 &&
      relBar === activeSection.bars - 1 &&
      (activeSection.id === "prechorus" || activeSection.id === "bridge")
    ) {
      triggerRiser(graph, time, sixteenthSec);
    }

    // 1. Drums & Tuned Timpani
    if (bp.drums.kick[stepInBar] && !isBridgeBreakdown) {
      triggerDrum(graph, "kick", time, timbres.drums, secIntensity * duckScale, chord.midiNotes[0]);
      if (updatePeaks) graph.strips.drums.peak = Math.min(1, graph.strips.drums.peak + 0.82);
    }
    if (bp.drums.snare[stepInBar] && !isIntroOrOutro && !isBridgeBreakdown) {
      triggerDrum(graph, "snare", time, timbres.drums, secIntensity * duckScale, chord.midiNotes[0]);
      if (updatePeaks) graph.strips.drums.peak = Math.min(1, graph.strips.drums.peak + 0.72);
    }
    if (bp.drums.hat[stepInBar] && (!isIntroOrOutro || stepInBar % 4 === 0)) {
      triggerDrum(graph, "hat", time, timbres.drums, secIntensity * 0.85 * duckScale, chord.midiNotes[0]);
      if (updatePeaks) graph.strips.drums.peak = Math.min(1, graph.strips.drums.peak + 0.35);
    }
    if (bp.drums.perc[stepInBar] && !isBridgeBreakdown) {
      triggerDrum(graph, "perc", time, timbres.drums, secIntensity * 0.9 * duckScale, chord.midiNotes[0]);
      if (updatePeaks) graph.strips.drums.peak = Math.min(1, graph.strips.drums.peak + 0.45);
    }

    // 2. Deep Sub-Bass & Contrabass Foundation
    const bassMidi = secBasses[barInSec][stepInBar];
    if (bassMidi && (!isIntroOrOutro || stepInBar === 0 || stepInBar === 8)) {
      triggerBass(graph, bassMidi, time, sixteenthSec * 2.6, timbres.bass);
      if (updatePeaks) graph.strips.bass.peak = Math.min(1, graph.strips.bass.peak + 0.82);
    }

    // 3. Orchestral Strings / Lyre Chords + Spiccato Ostinato / Arpeggios
    if (bp.chordPattern[stepInBar]) {
      const chordDur = sixteenthSec * (bp.chordPattern.filter(Boolean).length <= 2 ? 14 : 3.6);
      triggerChord(graph, chord.midiNotes, time, chordDur, timbres.chords);
      if (updatePeaks) graph.strips.chords.peak = Math.min(1, graph.strips.chords.peak + 0.68);
    }
    if ((bp.ostinatoPattern || [1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0])[stepInBar]) {
      const isArp = isIntroOrOutro || isBridgeBreakdown;
      triggerOstinato(graph, chord.midiNotes, stepInBar, time, sixteenthSec * 1.6, isArp, secIntensity * duckScale);
    }

    // 4. Brass / Baroque Harpsichord Lead Melody
    const leadMidi = secMelodies[barInSec][stepInBar];
    if (leadMidi && (!isIntroOrOutro || stepInBar % 4 === 0)) {
      const boostOct = activeSection.id === "chorus2" && stepInBar % 4 === 0 ? 12 : 0;
      triggerLead(graph, leadMidi + boostOct, time, sixteenthSec * 2.1, timbres.lead);
      if (updatePeaks) graph.strips.lead.peak = Math.min(1, graph.strips.lead.peak + 0.72);
    }

    // 5. Real Spoken/Chanted Latin Vocal Clip + Sung Formant Bed (when no real clip)
    const stepInLine = (relBar % 2) * 16 + stepInBar; // 0..31
    if (stepInLine === 0 && hasRealVocal) {
      triggerRealVocalClip(graph, vocalBuffers[vocalKey], time, sixteenthSec * 31.0);
      if (updatePeaks) graph.strips.vocal.peak = Math.min(1, graph.strips.vocal.peak + 0.95);
    }

    const syllables = (line && line.syllables) || [{ text: "lux", onset: "l", vowel: "u", coda: "x", stressed: true }];
    const singWindowSteps = 26;
    if (!hasRealVocal && stepInLine < singWindowSteps && syllables.length > 0) {
      const prevIdx = Math.floor(((stepInLine - 1) / singWindowSteps) * syllables.length);
      const curIdx = Math.floor((stepInLine / singWindowSteps) * syllables.length);
      if (stepInLine === 0 || curIdx !== prevIdx) {
        const syll = syllables[Math.min(syllables.length - 1, curIdx)];
        let nextChange = stepInLine + 1;
        while (nextChange < singWindowSteps && Math.floor((nextChange / singWindowSteps) * syllables.length) === curIdx) {
          nextChange++;
        }
        const syllDur = Math.max(0.14, (nextChange - stepInLine) * sixteenthSec * 0.94);

        const scaleIntervals = (Suite.SCALES[bp.scale] && Suite.SCALES[bp.scale].intervals) || [0, 2, 3, 5, 7, 9, 10];
        const rootIdx = Suite.NOTE_NAMES.indexOf(bp.key);
        const vocalBase = 60 + (rootIdx >= 0 ? rootIdx : 2);
        const melodicContour = [0, 2, 4, 3, 5, 4, 2, 1, 0, 2, 3, 4, 2, 1, 0, 0];
        const deg = melodicContour[curIdx % melodicContour.length] + (activeSection.intensity >= 0.95 ? 2 : 0);
        const vocalMidi = vocalBase + scaleIntervals[deg % scaleIntervals.length] + Math.floor(deg / scaleIntervals.length) * 12;

        triggerLatinSyllable(graph, vocalMidi, syll, time, syllDur, state.voiceType || "tenor", secIntensity);
        if (updatePeaks) graph.strips.vocal.peak = Math.min(1, graph.strips.vocal.peak + 0.88);
      }
    }

    // 6. SATB Cathedral Choir Harmony
    if (stepInBar === 0 || (stepInBar === 8 && secIntensity >= 0.7)) {
      const vowels = (line && line.vowels) || ["a", "o"];
      const vIdx = (relBar * 2 + (stepInBar === 8 ? 1 : 0)) % vowels.length;
      const choirBlend = (bp.fx.choirBlend || 0.75) * (0.55 + secIntensity * 0.45) * (hasRealVocal ? 0.78 : 1.0);
      triggerChoirHarmony(graph, chord.midiNotes, vowels[vIdx], time, sixteenthSec * 7.8, timbres.choir, choirBlend);
      if (updatePeaks) graph.strips.choir.peak = Math.min(1, graph.strips.choir.peak + 0.76);
    }

    // 7. Atmospheric Pad on beat 1 of every bar
    if (stepInBar === 0) {
      triggerAtmosphere(graph, chord.midiNotes, time, sixteenthSec * 15.6, timbres.atmos);
      if (updatePeaks) graph.strips.atmosphere.peak = Math.min(1, graph.strips.atmosphere.peak + 0.58);
    }
  }

  Suite.TRACK_DEFS = TRACK_DEFS;
  Suite.AudioEngine = AudioEngine;
})(window);
