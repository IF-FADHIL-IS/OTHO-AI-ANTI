/**
 * Ohto Ai Live2D ANTI (v3.1) — Local Browser Webcam Face Tracker
 * Adapted from OHTO AI OPEN (@mediapipe/tasks-vision ^0.10.22-rc.20250304 FaceLandmarker + OneEuroFilter).
 * Runs 100% locally in-browser using ./mediapipe/ (no cloud/paid APIs, no build step).
 */

export const MEDIAPIPE_BUNDLE_PATH = "./mediapipe/vision_bundle.mjs";
export const MEDIAPIPE_WASM_PATH = "./mediapipe/wasm";
export const MEDIAPIPE_MODEL_PATH = "./mediapipe/face_landmarker.task";

export function clamp(v, lo, hi) {
  if (!Number.isFinite(v)) return lo <= 0 && hi >= 0 ? 0 : lo;
  const c = Math.max(lo, Math.min(hi, v));
  return c === 0 ? 0 : c;
}

export function wrapAngleDeltaDeg(deg) {
  if (!Number.isFinite(deg)) return 0;
  const w = (((deg + 180) % 360) + 360) % 360 - 180;
  return w === 0 ? 0 : w;
}

export function matrixToEulerDeg(m) {
  const r00 = m[0], r10 = m[1], r20 = m[2];
  const r11 = m[5], r21 = m[6];
  const r12 = m[9], r22 = m[10];
  const sy = Math.sqrt(r00 * r00 + r10 * r10);
  const singular = sy < 1e-6;
  const pitch = singular ? Math.atan2(-r12, r11) : Math.atan2(r21, r22);
  const yaw = Math.atan2(-r20, sy);
  const roll = singular ? 0 : Math.atan2(r10, r00);
  const rad2deg = 180 / Math.PI;
  return { yaw: yaw * rad2deg, pitch: pitch * rad2deg, roll: roll * rad2deg };
}

export function isVideoFrameReady(video) {
  if (!video || video.readyState < 2) return false;
  return Number.isFinite(video.videoWidth) && Number.isFinite(video.videoHeight) && video.videoWidth > 0 && video.videoHeight > 0;
}

export function computeMonotonicVideoTimestampMs(nowMs, lastTimestampMs) {
  const raw = Number.isFinite(nowMs) ? Math.floor(nowMs) : 0;
  if (!Number.isFinite(lastTimestampMs) || lastTimestampMs < 0) return Math.max(0, raw);
  return Math.max(raw, Math.floor(lastTimestampMs) + 1);
}

/** Adaptive One-Euro Filter adapted directly from OPEN (tongue-Dsl24gHh.js). */
export class OneEuroFilter {
  constructor(minCutoff = 1.6, beta = 0.06, dCutoff = 1.0) {
    this.xPrev = null;
    this.dxPrev = 0;
    this.minCutoff = Number.isFinite(minCutoff) ? minCutoff : 1.6;
    this.beta = Number.isFinite(beta) ? beta : 0.06;
    this.dCutoff = Number.isFinite(dCutoff) ? dCutoff : 1.0;
  }
  alpha(cutoff, dt) {
    return 1 / (1 + 1 / (2 * Math.PI * Math.max(1e-4, cutoff)) / Math.max(0.001, dt));
  }
  setParams(minCutoff, beta) {
    if (Number.isFinite(minCutoff)) this.minCutoff = minCutoff;
    if (Number.isFinite(beta)) this.beta = beta;
  }
  reset() {
    this.xPrev = null;
    this.dxPrev = 0;
  }
  filter(x, dt) {
    if (!Number.isFinite(x) || !Number.isFinite(dt)) return this.xPrev ?? 0;
    if (this.xPrev === null || !Number.isFinite(this.xPrev) || !Number.isFinite(this.dxPrev)) {
      this.xPrev = x;
      this.dxPrev = 0;
      return x;
    }
    const dx = (x - this.xPrev) / Math.max(0.001, dt);
    const ad = this.alpha(this.dCutoff, dt);
    const dxHat = ad * dx + (1 - ad) * this.dxPrev;
    const cutoff = this.minCutoff + this.beta * Math.abs(dxHat);
    const a = this.alpha(cutoff, dt);
    const xHat = a * x + (1 - a) * this.xPrev;
    this.xPrev = xHat;
    this.dxPrev = dxHat;
    return xHat;
  }
}

/** Map calibrated MediaPipe Euler angles into ANTI ranges (HeadYaw clamped ±45°!). */
export function mapAntiHeadAngles(raw, calibration, sensitivity = 1.0, mirror = true) {
  const mirrorSign = mirror ? -1 : 1;
  const screenRightSign = mirror ? 1 : -1;
  return {
    yaw: clamp(wrapAngleDeltaDeg(raw.yaw - calibration.yaw) * 1.18 * sensitivity * mirrorSign, -45, 45),
    pitch: clamp(-wrapAngleDeltaDeg(raw.pitch - calibration.pitch) * 1.28 * sensitivity, -25, 25),
    roll: clamp(wrapAngleDeltaDeg(raw.roll - calibration.roll) * 1.08 * sensitivity * screenRightSign, -20, 20),
  };
}

/** Map ARKit 52 eye blendshapes to ANTI eyeL/eyeR/gazeX/gazeY. */
export function mapAntiEyes(bs, sensitivity = 1.0, mirror = true) {
  const blinkL = bs.eyeBlinkLeft ?? 0;
  const blinkR = bs.eyeBlinkRight ?? 0;
  const wideL = bs.eyeWideLeft ?? 0;
  const wideR = bs.eyeWideRight ?? 0;
  const lookOutL = bs.eyeLookOutLeft ?? 0;
  const lookInL = bs.eyeLookInLeft ?? 0;
  const lookOutR = bs.eyeLookOutRight ?? 0;
  const lookInR = bs.eyeLookInRight ?? 0;
  const lookUp = ((bs.eyeLookUpLeft ?? 0) + (bs.eyeLookUpRight ?? 0)) * 0.5;
  const lookDown = ((bs.eyeLookDownLeft ?? 0) + (bs.eyeLookDownRight ?? 0)) * 0.5;
  const rawGazeX = (lookOutR - lookInR + (lookInL - lookOutL)) * 0.95;
  const rawGazeY = (lookUp - lookDown) * 1.35;
  const rawOpenL = clamp(1 - blinkL * 1.38 * sensitivity + wideL * 0.42, 0, 1.2);
  const rawOpenR = clamp(1 - blinkR * 1.38 * sensitivity + wideR * 0.42, 0, 1.2);
  const gazeXSign = mirror ? 1 : -1;
  return {
    eyeL: mirror ? rawOpenR : rawOpenL,
    eyeR: mirror ? rawOpenL : rawOpenR,
    gazeX: clamp(rawGazeX * sensitivity * gazeXSign, -1, 1),
    // Canvas rig uses gazeY > 0 = look DOWN, gazeY < 0 = look UP
    gazeY: clamp(-rawGazeY * sensitivity, -1, 1),
    blinkL,
    blinkR,
  };
}

/** Map ARKit mouth blendshapes into ANTI's 8 discrete mouth PNG shapes + brow/blush cues. */
export function mapAntiMouth(bs, calibratedJaw = 0, sensitivity = 1.0) {
  const read = (k) => clamp(Number.isFinite(bs[k]) ? bs[k] : 0, 0, 1);
  const rawJaw = read("jawOpen");
  const mouthClose = read("mouthClose");
  const effectiveJaw = Math.max(0, rawJaw - calibratedJaw * 0.5 - mouthClose * 0.45);
  const open = effectiveJaw <= 0.04 ? 0 : clamp((effectiveJaw - 0.04) * 1.85 * sensitivity, 0, 1);
  const smile = (read("mouthSmileLeft") + read("mouthSmileRight")) * 0.5;
  const frown = (read("mouthFrownLeft") + read("mouthFrownRight")) * 0.5;
  const pucker = clamp(read("mouthPucker") * 1.45 * sensitivity, 0, 1);
  const funnel = clamp(read("mouthFunnel") * 1.55 * sensitivity, 0, 1);

  let shape = "Closed";
  if (open <= 0.14) {
    if (smile > 0.36) shape = "Happy";
    else if (frown > 0.30) shape = "Sad";
    else shape = "Closed";
  } else if (funnel > 0.40 || (open > 0.42 && pucker > 0.30)) {
    shape = "O";
  } else if (pucker > 0.34 && open < 0.55) {
    shape = "U";
  } else if (smile > 0.34 && open < 0.42) {
    shape = "I";
  } else if (open < 0.36) {
    shape = "E";
  } else {
    shape = "A";
  }

  const browUpInner = read("browInnerUp");
  const browUpL = read("browOuterUpLeft");
  const browUpR = read("browOuterUpRight");
  const browDownL = read("browDownLeft");
  const browDownR = read("browDownRight");
  const browLY = clamp((browDownL * 1.15 - browUpL * 0.72 - browUpInner * 0.52) * 7.5, -7, 6);
  const browRY = clamp((browDownR * 1.15 - browUpR * 0.72 - browUpInner * 0.52) * 7.5, -7, 6);
  const browAng = clamp(((browDownL + browDownR) * 0.5 - browUpInner) * 0.42, -0.32, 0.32);
  const blush = clamp(smile * 0.55 + read("cheekPuff") * 0.35, 0, 0.7);
  return { open, shape, smile, frown, pucker, funnel, browLY, browRY, browAng, blush };
}

export class AntiWebcamFaceTracker {
  constructor(options = {}) {
    this.bundlePath = options.bundlePath || MEDIAPIPE_BUNDLE_PATH;
    this.wasmPath = options.wasmPath || MEDIAPIPE_WASM_PATH;
    this.modelPath = options.modelPath || MEDIAPIPE_MODEL_PATH;
    this.landmarker = null;
    this.stream = null;
    this.video = null;
    this.running = false;
    this.starting = false;
    this.sessionSeq = 0;
    this.lastVideoTime = -1;
    this.lastDetectTimestampMs = -1;
    this.lastStepMs = performance.now();
    this.lastFaceSeenMs = 0;
    this.fpsSince = performance.now();
    this.frameCount = 0;
    this.currentFps = 0;
    this.delegateUsed = "none";
    this.calibration = { yaw: 0, pitch: 0, roll: 0, jaw: 0 };
    this.lastRaw = { yaw: 0, pitch: 0, roll: 0, jaw: 0 };
    this.hasSample = false;
    this.filters = new Map();
    this.smoothed = {};
    this.lastMouthShape = "Closed";
    this.mouthHoldMs = 0;
    this.trackCleanups = [];
    this.visibilityDoc = null;
    this.onEnded = null;
  }

  async initLandmarker(session) {
    if (this.landmarker) return;
    const mod = await import(this.bundlePath);
    if (session !== this.sessionSeq) return;
    const { FaceLandmarker, FilesetResolver } = mod;
    const fileset = await FilesetResolver.forVisionTasks(this.wasmPath);
    if (session !== this.sessionSeq) return;
    const make = (delegate) => FaceLandmarker.createFromOptions(fileset, {
      baseOptions: { modelAssetPath: this.modelPath, delegate },
      outputFaceBlendshapes: true,
      outputFacialTransformationMatrixes: true,
      runningMode: "VIDEO",
      numFaces: 1,
    });
    let lm;
    try {
      lm = await make("GPU");
      this.delegateUsed = "GPU";
    } catch {
      if (session !== this.sessionSeq) return;
      lm = await make("CPU");
      this.delegateUsed = "CPU";
    }
    if (session !== this.sessionSeq) {
      try { lm.close(); } catch {}
      return;
    }
    this.landmarker = lm;
  }

  handleVisibilityChange = () => {
    if (!this.video || !this.stream || this.visibilityDoc?.hidden) return;
    if (this.video.paused) Promise.resolve(this.video.play()).catch(() => {});
  };

  attachVisibilityListener(video) {
    const doc = video?.ownerDocument ?? (typeof document !== "undefined" ? document : null);
    if (this.visibilityDoc === doc) return;
    this.detachVisibilityListener();
    if (doc?.addEventListener) {
      doc.addEventListener("visibilitychange", this.handleVisibilityChange);
      this.visibilityDoc = doc;
    }
  }

  detachVisibilityListener() {
    if (this.visibilityDoc?.removeEventListener) {
      this.visibilityDoc.removeEventListener("visibilitychange", this.handleVisibilityChange);
    }
    this.visibilityDoc = null;
  }

  async start(videoEl, onEnded) {
    this.stop();
    const session = this.sessionSeq;
    this.starting = true;
    this.video = videoEl;
    this.onEnded = onEnded || null;
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("Browser webcam API (getUserMedia) is unavailable in this context. Serve over http://localhost.");
      }
      const camPromise = navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 640 },
          height: { ideal: 480 },
          facingMode: "user",
          frameRate: { ideal: 30 },
        },
        audio: false,
      }).then(async (stream) => {
        if (session !== this.sessionSeq) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        this.stream = stream;
        for (const track of stream.getVideoTracks()) {
          if (typeof track.addEventListener === "function") {
            const onTrackEnd = () => {
              if (this.sessionSeq !== session) return;
              this.stop();
              this.onEnded?.();
            };
            track.addEventListener("ended", onTrackEnd, { once: true });
            this.trackCleanups.push(() => track.removeEventListener?.("ended", onTrackEnd));
          }
        }
        videoEl.srcObject = stream;
        this.attachVisibilityListener(videoEl);
        await videoEl.play();
      });

      const lmPromise = this.initLandmarker(session);
      await Promise.all([camPromise, lmPromise]);
      if (session !== this.sessionSeq) return;
      this.running = true;
      this.starting = false;
      this.lastStepMs = performance.now();
      this.fpsSince = this.lastStepMs;
      this.frameCount = 0;
      this.currentFps = 0;
      this.lastVideoTime = -1;
    } catch (err) {
      if (session === this.sessionSeq) {
        this.starting = false;
        this.stop();
      }
      throw err;
    }
  }

  stop() {
    this.sessionSeq++;
    this.running = false;
    this.starting = false;
    this.detachVisibilityListener();
    for (const c of this.trackCleanups) c();
    this.trackCleanups = [];
    this.filters.clear();
    this.smoothed = {};
    this.lastVideoTime = -1;
    this.hasSample = false;
    this.currentFps = 0;
    this.frameCount = 0;
    if (this.stream) {
      this.stream.getTracks().forEach((t) => t.stop());
      this.stream = null;
    }
    if (this.video) {
      this.video.srcObject = null;
      this.video = null;
    }
  }

  calibrateNeutral() {
    if (!this.hasSample) return false;
    this.calibration = { ...this.lastRaw };
    this.filters.clear();
    return true;
  }

  /** Smooth One-Euro filtering shared by both live webcam & deterministic QA mock frames. */
  processSignals(rawPose, bs, cfg = {}, nowMs = performance.now()) {
    const dt = clamp((nowMs - this.lastStepMs) / 1000, 0.004, 0.1);
    this.lastStepMs = nowMs;
    this.lastRaw = {
      yaw: Number.isFinite(rawPose.yaw) ? rawPose.yaw : 0,
      pitch: Number.isFinite(rawPose.pitch) ? rawPose.pitch : 0,
      roll: Number.isFinite(rawPose.roll) ? rawPose.roll : 0,
      jaw: Number.isFinite(bs.jawOpen) ? bs.jawOpen : 0,
    };
    this.hasSample = true;
    this.lastFaceSeenMs = nowMs;

    const headSens = cfg.headSensitivity ?? 1.0;
    const eyeSens = cfg.eyeSensitivity ?? 1.0;
    const mouthSens = cfg.mouthSensitivity ?? 1.0;
    const mirror = cfg.mirror !== false;
    const smoothing = clamp(cfg.smoothing ?? 0.35, 0, 1);

    const head = mapAntiHeadAngles(this.lastRaw, this.calibration, headSens, mirror);
    const eyes = mapAntiEyes(bs, eyeSens, mirror);
    const mouth = mapAntiMouth(bs, this.calibration.jaw, mouthSens);

    const target = {
      yaw: head.yaw,
      pitch: head.pitch,
      roll: head.roll,
      eyeL: eyes.eyeL,
      eyeR: eyes.eyeR,
      gazeX: eyes.gazeX,
      gazeY: eyes.gazeY,
      browLY: mouth.browLY,
      browRY: mouth.browRY,
      browAng: mouth.browAng,
      blush: mouth.blush,
    };

    const baseMinCutoff = 0.75 + (1 - smoothing) * 3.8;
    const baseBeta = 0.025 + (1 - smoothing) * 0.14;
    for (const k of Object.keys(target)) {
      const snappy = k.startsWith("eye") || k.startsWith("gaze");
      const minC = snappy ? baseMinCutoff * 1.7 : baseMinCutoff;
      const beta = snappy ? baseBeta * 1.8 : baseBeta;
      let f = this.filters.get(k);
      if (!f) {
        f = new OneEuroFilter(minC, beta);
        this.filters.set(k, f);
      } else {
        f.setParams(minC, beta);
      }
      this.smoothed[k] = f.filter(target[k], dt);
    }

    // Clamp filtered yaw strictly inside ±45° even under filter overshoot
    this.smoothed.yaw = clamp(this.smoothed.yaw, -45, 45);
    this.smoothed.pitch = clamp(this.smoothed.pitch, -25, 25);
    this.smoothed.roll = clamp(this.smoothed.roll, -20, 20);
    this.smoothed.eyeL = clamp(this.smoothed.eyeL, 0, 1.2);
    this.smoothed.eyeR = clamp(this.smoothed.eyeR, 0, 1.2);
    this.smoothed.gazeX = clamp(this.smoothed.gazeX, -1, 1);
    this.smoothed.gazeY = clamp(this.smoothed.gazeY, -1, 1);

    // Light debounce on discrete mouth shape so vowels feel natural without flicker
    if (mouth.shape !== this.lastMouthShape && nowMs - this.mouthHoldMs >= 45) {
      this.lastMouthShape = mouth.shape;
      this.mouthHoldMs = nowMs;
    }

    return {
      faceDetected: true,
      params: { ...this.smoothed, mouth: this.lastMouthShape },
      telemetry: {
        active: this.running,
        faceDetected: true,
        fps: this.currentFps,
        delegate: this.delegateUsed,
        yaw: this.smoothed.yaw,
        pitch: this.smoothed.pitch,
        roll: this.smoothed.roll,
        jawOpen: mouth.open,
        mouth: this.lastMouthShape,
        blinkL: eyes.blinkL,
        blinkR: eyes.blinkR,
      },
    };
  }

  step(cfg = {}) {
    if (!this.running || !this.video || !this.landmarker || !isVideoFrameReady(this.video)) {
      return { faceDetected: false, lostMs: 0, telemetry: { active: this.running, faceDetected: false, fps: this.currentFps, delegate: this.delegateUsed } };
    }
    const now = performance.now();
    if (this.video.currentTime === this.lastVideoTime) {
      const lostMs = this.lastFaceSeenMs > 0 ? now - this.lastFaceSeenMs : 9999;
      return {
        faceDetected: lostMs < 400 && Object.keys(this.smoothed).length > 0,
        cached: true,
        lostMs,
        params: Object.keys(this.smoothed).length > 0 ? { ...this.smoothed, mouth: this.lastMouthShape } : null,
        telemetry: { active: true, faceDetected: lostMs < 400, fps: this.currentFps, delegate: this.delegateUsed },
      };
    }
    this.lastVideoTime = this.video.currentTime;
    const ts = computeMonotonicVideoTimestampMs(now, this.lastDetectTimestampMs);
    this.lastDetectTimestampMs = ts;

    let result;
    try {
      result = this.landmarker.detectForVideo(this.video, ts);
    } catch {
      return { faceDetected: false, lostMs: now - this.lastFaceSeenMs, telemetry: { active: true, faceDetected: false, fps: this.currentFps, delegate: this.delegateUsed } };
    }

    this.frameCount++;
    if (now - this.fpsSince >= 1000) {
      this.currentFps = Math.round((this.frameCount * 1000) / (now - this.fpsSince));
      this.frameCount = 0;
      this.fpsSince = now;
    }

    const lm = result?.faceLandmarks?.[0];
    if (!Array.isArray(lm) || lm.length === 0) {
      const lostMs = this.lastFaceSeenMs > 0 ? now - this.lastFaceSeenMs : 9999;
      return {
        faceDetected: false,
        lostMs,
        params: null,
        telemetry: { active: true, faceDetected: false, fps: this.currentFps, delegate: this.delegateUsed },
      };
    }

    const bs = {};
    const cats = result?.faceBlendshapes?.[0]?.categories;
    if (Array.isArray(cats)) {
      for (const c of cats) bs[c.categoryName] = c.score;
    }

    let rawPose = { yaw: 0, pitch: 0, roll: 0 };
    const mat = result?.facialTransformationMatrixes?.[0]?.data;
    if (mat && mat.length >= 16) {
      const euler = matrixToEulerDeg(mat);
      if (Number.isFinite(euler.yaw) && Number.isFinite(euler.pitch) && Number.isFinite(euler.roll)) {
        rawPose = euler;
      }
    }
    return this.processSignals(rawPose, bs, cfg, now);
  }
}
