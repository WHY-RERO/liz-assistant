import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

const NOISE = `
vec3 mod289(vec3 x){return x-floor(x*(1.0/289.0))*289.0;}
vec4 mod289(vec4 x){return x-floor(x*(1.0/289.0))*289.0;}
vec4 permute(vec4 x){return mod289(((x*34.0)+10.0)*x);}
vec4 taylorInvSqrt(vec4 r){return 1.79284291400159-0.85373472095314*r;}
float snoise(vec3 v){
  const vec2 C=vec2(1.0/6.0,1.0/3.0);const vec4 D=vec4(0.0,0.5,1.0,2.0);
  vec3 i=floor(v+dot(v,C.yyy));vec3 x0=v-i+dot(i,C.xxx);
  vec3 g=step(x0.yzx,x0.xyz);vec3 l=1.0-g;vec3 i1=min(g.xyz,l.zxy);vec3 i2=max(g.xyz,l.zxy);
  vec3 x1=x0-i1+C.xxx;vec3 x2=x0-i2+C.yyy;vec3 x3=x0-D.yyy;
  i=mod289(i);
  vec4 p=permute(permute(permute(i.z+vec4(0.0,i1.z,i2.z,1.0))+i.y+vec4(0.0,i1.y,i2.y,1.0))+i.x+vec4(0.0,i1.x,i2.x,1.0));
  float n_=0.142857142857;vec3 ns=n_*D.wyz-D.xzx;
  vec4 j=p-49.0*floor(p*ns.z*ns.z);vec4 x_=floor(j*ns.z);vec4 y_=floor(j-7.0*x_);
  vec4 x=x_*ns.x+ns.yyyy;vec4 y=y_*ns.x+ns.yyyy;vec4 h=1.0-abs(x)-abs(y);
  vec4 b0=vec4(x.xy,y.xy);vec4 b1=vec4(x.zw,y.zw);
  vec4 s0=floor(b0)*2.0+1.0;vec4 s1=floor(b1)*2.0+1.0;vec4 sh=-step(h,vec4(0.0));
  vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy;vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
  vec3 p0=vec3(a0.xy,h.x);vec3 p1=vec3(a0.zw,h.y);vec3 p2=vec3(a1.xy,h.z);vec3 p3=vec3(a1.zw,h.w);
  vec4 norm=taylorInvSqrt(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3)));
  p0*=norm.x;p1*=norm.y;p2*=norm.z;p3*=norm.w;
  vec4 m=max(0.5-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.0);m=m*m;
  return 105.0*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));
}`;

export const PALETTE = {
  LISTENING: ["#00e5ff", "#3b5bff"],
  SPEAKING: ["#1a9dff", "#9b4dff"],
  THINKING: ["#ff9f1c", "#ff3d7f"],
  ERROR: ["#ff2d55", "#ff7a00"],
  INITIALISING: ["#4d7cff", "#b44cff"],
  NO_KEY: ["#ff9f1c", "#ff3d7f"],
  PAUSED: ["#5d7a8a", "#2c3e50"],
  OFFLINE: ["#2a6a84", "#1b2a4a"],
};

const ADD = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };

function glowTexture() {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const g = c.getContext("2d");
  const r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  r.addColorStop(0, "rgba(255,255,255,1)");
  r.addColorStop(0.15, "rgba(255,255,255,.55)");
  r.addColorStop(0.4, "rgba(255,255,255,.15)");
  r.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = r;
  g.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export class CoreScene {
  constructor(canvas) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.25));
    this.renderer.setClearColor(0x01040a, 1);
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.0;

    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.FogExp2(0x01040a, 0.028);
    this.camera = new THREE.PerspectiveCamera(40, 1, 0.1, 300);
    this.camera.position.set(0, 0.4, 11);
    this.look = new THREE.Vector3(0, -0.1, 0);

    this.color = new THREE.Color(PALETTE.OFFLINE[0]);
    this.accent = new THREE.Color(PALETTE.OFFLINE[1]);
    this.targetColor = this.color.clone();
    this.targetAccent = this.accent.clone();
    this.mic = 0;
    this.out = 0;
    this.micT = 0;
    this.outT = 0;
    this.level = 0;
    this.think = 0;
    this.thinkT = 0;
    this.dim = 1;
    this.dimT = 1;
    this.pulseV = 0;
    this.t = 0;
    this.intro = 0;
    this.mouse = new THREE.Vector2();
    this.par = new THREE.Vector2();
    this.glowTex = glowTexture();

    this.rig = new THREE.Group();
    this.rig.position.y = 0.75;
    this.scene.add(this.rig);
    this.colored = [];
    this.accented = [];

    this.buildCore();
    this.buildRings();
    this.buildBars();
    this.buildParticles();
    this.buildFloor();
    this.buildDust();

    this.composer = new EffectComposer(this.renderer);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(512, 512), 0.9, 0.45, 0.55);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());

    this.resize();
    window.addEventListener("resize", () => this.resize());
    window.addEventListener("pointermove", (e) => {
      this.mouse.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight * 2 - 1));
    });
  }

  tint(mat, accent = false, mult = 1) {
    (accent ? this.accented : this.colored).push({ mat, mult });
    return mat;
  }

  buildCore() {
    this.coreMat = new THREE.ShaderMaterial({
      uniforms: { uTime: { value: 0 }, uAmp: { value: 0.05 }, uColor: { value: new THREE.Color() }, uAccent: { value: new THREE.Color() }, uGlow: { value: 1 } },
      vertexShader: `${NOISE}
        uniform float uTime; uniform float uAmp;
        varying vec3 vN; varying vec3 vV; varying float vD;
        void main(){
          float n = snoise(normal*1.7 + vec3(uTime*0.35));
          float n2 = snoise(normal*4.5 - vec3(uTime*0.9))*0.4;
          float d = (n + n2) * uAmp;
          vD = d;
          vec4 mv = modelViewMatrix * vec4(position + normal*d, 1.0);
          vN = normalize(normalMatrix * normal);
          vV = normalize(-mv.xyz);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        uniform vec3 uColor; uniform vec3 uAccent; uniform float uGlow;
        varying vec3 vN; varying vec3 vV; varying float vD;
        void main(){
          float ndv = max(dot(vN, vV), 0.0);
          float f = pow(1.0 - ndv, 2.4);
          vec3 base = mix(uAccent * 0.55, uColor * 0.9, clamp(0.5 + vD * 4.0, 0.0, 1.0));
          vec3 col = base * 0.5 + uColor * f * 2.2 * uGlow + vec3(1.0) * pow(f, 7.0) * 0.5;
          col += mix(uColor, vec3(1.0), 0.6) * pow(ndv, 5.0) * 1.3 * uGlow;
          gl_FragColor = vec4(col, 1.0);
        }`,
    });
    this.core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.95, 48), this.coreMat);
    this.rig.add(this.core);

    const wire = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(1.18, 1)),
      this.tint(new THREE.LineBasicMaterial({ ...ADD, opacity: 0.55 }), true, 1.4));
    this.wire = wire;
    this.rig.add(wire);
    const wire2 = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.OctahedronGeometry(1.32, 0)),
      this.tint(new THREE.LineBasicMaterial({ ...ADD, opacity: 0.35 }), false, 1));
    this.wire2 = wire2;
    this.rig.add(wire2);

    this.halo = new THREE.Sprite(this.tint(new THREE.SpriteMaterial({ map: this.glowTex, ...ADD, opacity: 0.55 }), false, 1));
    this.halo.scale.setScalar(5.2);
    this.rig.add(this.halo);
    this.halo2 = new THREE.Sprite(this.tint(new THREE.SpriteMaterial({ map: this.glowTex, ...ADD, opacity: 0.35 }), true, 1));
    this.halo2.scale.setScalar(8.5);
    this.rig.add(this.halo2);
  }

  buildRings() {
    this.tori = [];
    const specs = [
      [2.35, 1.2, 0.25, 0.32, false],
      [2.75, -1.05, -0.55, -0.22, true],
      [1.95, 0.35, 1.15, 0.5, false],
      [3.15, 1.45, -0.2, 0.12, true],
    ];
    for (const [r, rx, ry, speed, acc] of specs) {
      const pivot = new THREE.Group();
      pivot.rotation.set(rx, ry, 0);
      const spin = new THREE.Group();
      pivot.add(spin);
      const torus = new THREE.Mesh(new THREE.TorusGeometry(r, 0.007, 6, 320), this.tint(new THREE.MeshBasicMaterial({ ...ADD, opacity: 0.9 }), acc, 1.3));
      spin.add(torus);
      const sat = new THREE.Sprite(this.tint(new THREE.SpriteMaterial({ map: this.glowTex, ...ADD, opacity: 1 }), false, 2));
      sat.scale.setScalar(0.3);
      sat.position.set(r, 0, 0);
      spin.add(sat);
      const dot = new THREE.Mesh(new THREE.SphereGeometry(0.04, 12, 12), new THREE.MeshBasicMaterial({ color: 0xffffff }));
      dot.position.copy(sat.position);
      spin.add(dot);
      this.rig.add(pivot);
      this.tori.push({ spin, speed });
    }

    this.flat = new THREE.Group();
    this.rig.add(this.flat);
    const segA = new THREE.Group();
    for (let i = 0; i < 6; i++) {
      const m = new THREE.Mesh(new THREE.RingGeometry(2.05, 2.11, 48, 1, i * Math.PI / 3, Math.PI / 3 - 0.2), this.tint(new THREE.MeshBasicMaterial({ ...ADD, opacity: 0.85, side: THREE.DoubleSide }), false, 1.3));
      segA.add(m);
    }
    const segB = new THREE.Group();
    for (let i = 0; i < 36; i++) {
      const m = new THREE.Mesh(new THREE.RingGeometry(2.17, 2.19, 6, 1, i * Math.PI / 18, Math.PI / 18 - 0.05), this.tint(new THREE.MeshBasicMaterial({ ...ADD, opacity: 0.5, side: THREE.DoubleSide }), true, 1.2));
      segB.add(m);
    }
    const tickPts = [];
    for (let i = 0; i < 180; i++) {
      const a = i / 180 * Math.PI * 2;
      const r0 = 2.42, r1 = i % 5 === 0 ? 2.56 : 2.48;
      tickPts.push(Math.cos(a) * r0, Math.sin(a) * r0, 0, Math.cos(a) * r1, Math.sin(a) * r1, 0);
    }
    const tg = new THREE.BufferGeometry();
    tg.setAttribute("position", new THREE.Float32BufferAttribute(tickPts, 3));
    const ticks = new THREE.LineSegments(tg, this.tint(new THREE.LineBasicMaterial({ ...ADD, opacity: 0.55 }), false, 1));
    this.thinkArcs = new THREE.Group();
    const amber = new THREE.MeshBasicMaterial({ ...ADD, color: new THREE.Color("#ff9f1c").multiplyScalar(2), opacity: 0, side: THREE.DoubleSide });
    this.thinkMat = amber;
    for (let i = 0; i < 2; i++) this.thinkArcs.add(new THREE.Mesh(new THREE.RingGeometry(2.26, 2.33, 64, 1, i * Math.PI, 1.2), amber));
    this.flat.add(segA, segB, ticks, this.thinkArcs);
    this.segA = segA;
    this.segB = segB;
    this.ticks = ticks;
  }

  buildBars() {
    this.barCount = 144;
    this.barVals = new Float32Array(this.barCount);
    this.barMat = this.tint(new THREE.MeshBasicMaterial({ ...ADD, opacity: 0.75 }), false, 0.9);
    this.bars = new THREE.InstancedMesh(new THREE.BoxGeometry(0.03, 1, 0.03), this.barMat, this.barCount);
    this.bars.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.dummy = new THREE.Object3D();
    this.rig.add(this.bars);
  }

  buildParticles() {
    const n = 2600;
    const pos = new Float32Array(n * 3), ph = new Float32Array(n), rad = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const u = Math.random() * 2 - 1, th = Math.random() * Math.PI * 2, s = Math.sqrt(1 - u * u);
      const r = 1.45 + Math.pow(Math.random(), 3) * 1.6;
      pos[i * 3] = s * Math.cos(th) * r; pos[i * 3 + 1] = u * r; pos[i * 3 + 2] = s * Math.sin(th) * r;
      ph[i] = Math.random() * 6.28; rad[i] = r;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("aPh", new THREE.BufferAttribute(ph, 1));
    this.partMat = new THREE.ShaderMaterial({
      ...ADD,
      uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color() }, uAccent: { value: new THREE.Color() }, uLevel: { value: 0 }, uPx: { value: 1 } },
      vertexShader: `
        attribute float aPh; uniform float uTime; uniform float uLevel; uniform float uPx;
        varying float vA; varying float vMix;
        void main(){
          vec3 p = position * (1.0 + uLevel * 0.12 * sin(aPh * 3.0 + uTime * 4.0));
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          float tw = 0.5 + 0.5 * sin(uTime * 2.2 + aPh * 7.0);
          vA = 0.25 + 0.75 * tw;
          vMix = fract(aPh * 3.7);
          gl_PointSize = (1.0 + tw * 1.8 + uLevel * 0.8) * uPx * (8.0 / -mv.z);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        uniform vec3 uColor; uniform vec3 uAccent; varying float vA; varying float vMix;
        void main(){
          float d = length(gl_PointCoord - 0.5);
          float a = smoothstep(0.5, 0.0, d) * vA;
          gl_FragColor = vec4(mix(uColor, uAccent, vMix * 0.6) * 0.5 * a, a);
        }`,
    });
    this.particles = new THREE.Points(g, this.partMat);
    this.rig.add(this.particles);
  }

  buildFloor() {
    const y = -2.55;
    this.floorMat = new THREE.ShaderMaterial({
      ...ADD,
      side: THREE.DoubleSide,
      uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color() }, uAccent: { value: new THREE.Color() }, uLevel: { value: 0 } },
      vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `
        uniform float uTime; uniform vec3 uColor; uniform vec3 uAccent; uniform float uLevel; varying vec3 vW;
        float grid(vec2 p, float s, float w){ vec2 q = p / s; vec2 g = abs(fract(q - 0.5) - 0.5) / (fwidth(q) * w); return 1.0 - min(min(g.x, g.y), 1.0); }
        void main(){
          float d = length(vW.xz);
          float fade = exp(-d * 0.11);
          float g = grid(vW.xz, 0.8, 1.0) * 0.45 + grid(vW.xz, 4.0, 1.4) * 0.7;
          float wave = smoothstep(0.08, 0.0, abs(d - mod(uTime * 2.2, 22.0))) * 1.2;
          float spot = exp(-d * d * 0.5);
          float rings = smoothstep(0.03, 0.0, abs(d - 1.2)) + smoothstep(0.02, 0.0, abs(d - 1.55)) * 0.7;
          vec3 col = mix(uAccent, uColor, fade) * (g * fade * 0.55 + wave * fade * 0.6) + uColor * (spot * 0.2 + rings * 0.9);
          gl_FragColor = vec4(col, 1.0);
        }`,
    });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), this.floorMat);
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = y;
    this.scene.add(floor);

    const h = this.rig.position.y - y - 0.6;
    this.beamMat = new THREE.ShaderMaterial({
      ...ADD,
      side: THREE.DoubleSide,
      uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color() }, uLevel: { value: 0 } },
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
      fragmentShader: `
        uniform float uTime; uniform vec3 uColor; uniform float uLevel; varying vec2 vUv;
        void main(){
          float a = pow(1.0 - vUv.y, 1.6) * 0.22 + pow(vUv.y, 3.0) * 0.1;
          float streak = 0.6 + 0.4 * sin(vUv.x * 60.0 + uTime * 3.0) * sin(vUv.x * 23.0 - uTime * 1.3);
          float flick = 0.85 + 0.15 * sin(uTime * 37.0);
          gl_FragColor = vec4(uColor * a * streak * flick * (0.45 + uLevel * 0.15), 1.0);
        }`,
    });
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.75, 1.25, h, 64, 1, true), this.beamMat);
    beam.position.y = y + h / 2;
    this.scene.add(beam);

    this.emitter = new THREE.Group();
    this.emitter.position.y = y + 0.01;
    this.emitter.rotation.x = -Math.PI / 2;
    for (const [r0, r1, n, gap, acc] of [[1.18, 1.24, 1, 0, false], [1.48, 1.5, 24, 0.08, true], [0.9, 0.93, 3, 0.5, false]]) {
      for (let i = 0; i < n; i++) {
        const len = Math.PI * 2 / n;
        this.emitter.add(new THREE.Mesh(new THREE.RingGeometry(r0, r1, 96, 1, i * len, len - gap), this.tint(new THREE.MeshBasicMaterial({ ...ADD, opacity: 0.9, side: THREE.DoubleSide }), acc, 1.8)));
      }
    }
    this.scene.add(this.emitter);
  }

  buildDust() {
    const n = 1600;
    const pos = new Float32Array(n * 3), ph = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 60;
      pos[i * 3 + 1] = Math.random() * 22 - 4;
      pos[i * 3 + 2] = -Math.random() * 45 + 4;
      ph[i] = Math.random() * 6.28;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("aPh", new THREE.BufferAttribute(ph, 1));
    this.dustMat = new THREE.ShaderMaterial({
      ...ADD,
      uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color() }, uAccent: { value: new THREE.Color() }, uPx: { value: 1 } },
      vertexShader: `
        attribute float aPh; uniform float uTime; uniform float uPx; varying float vA; varying float vM;
        void main(){
          vec3 p = position;
          p.y = mod(p.y + uTime * (0.08 + fract(aPh) * 0.12) + 4.0, 22.0) - 4.0;
          p.x += sin(uTime * 0.2 + aPh) * 0.4;
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          vA = 0.35 + 0.65 * (0.5 + 0.5 * sin(uTime * 1.3 + aPh * 5.0));
          vM = fract(aPh * 1.7);
          gl_PointSize = (1.5 + fract(aPh * 9.1) * 3.0) * uPx * (12.0 / -mv.z);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        uniform vec3 uColor; uniform vec3 uAccent; varying float vA; varying float vM;
        void main(){ float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d) * vA * 0.55; gl_FragColor = vec4(mix(uColor, uAccent, vM) * a, a); }`,
    });
    this.scene.add(new THREE.Points(g, this.dustMat));
  }

  setState(state) {
    const p = PALETTE[state] || PALETTE.OFFLINE;
    this.targetColor.set(p[0]);
    this.targetAccent.set(p[1]);
    this.thinkT = state === "THINKING" ? 1 : 0;
    this.dimT = state === "OFFLINE" || state === "PAUSED" ? 0.45 : 1;
  }

  setCompact(on) { this.compact = on; }
  setMuted(m) { this.muted = m; }
  setLevels(mic, out) { this.micT = mic; this.outT = out; }
  pulse(v = 1) { this.pulseV = Math.max(this.pulseV, v); }
  get activity() { return this.level; }

  resize() {
    const w = innerWidth, h = innerHeight;
    this.renderer.setSize(w, h, false);
    this.composer.setSize(w, h);
    this.bloom.setSize(w * 0.5, h * 0.5);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    const px = this.renderer.getPixelRatio() * h / 900;
    this.partMat.uniforms.uPx.value = px;
    this.dustMat.uniforms.uPx.value = px;
  }

  update(dt) {
    const t = (this.t += dt);
    const k = (s) => 1 - Math.exp(-dt * s);
    this.intro = Math.min(1, this.intro + dt * 0.45);
    const ease = 1 - Math.pow(1 - this.intro, 3);
    this.color.lerp(this.targetColor, k(3.5));
    this.accent.lerp(this.targetAccent, k(3.5));
    this.mic += (this.micT - this.mic) * k(14);
    this.out += (this.outT - this.out) * k(14);
    this.level += (Math.max(this.mic, this.out) - this.level) * k(9);
    this.think += (this.thinkT - this.think) * k(3);
    this.dim += (this.dimT - this.dim) * k(3);
    this.pulseV = Math.max(0, this.pulseV - dt * 1.5);
    const L = this.level, life = this.dim * ease;

    for (const { mat, mult } of this.colored) mat.color.copy(this.color).multiplyScalar(mult * life);
    for (const { mat, mult } of this.accented) mat.color.copy(this.accent).multiplyScalar(mult * life);

    const u = this.coreMat.uniforms;
    u.uTime.value = t;
    u.uAmp.value = 0.045 + L * 0.32 + this.pulseV * 0.08 + this.think * 0.05;
    u.uColor.value.copy(this.color);
    u.uAccent.value.copy(this.accent);
    u.uGlow.value = (0.8 + L * 0.3 + this.pulseV * 0.25) * life;
    const s = (0.82 + 0.18 * ease) * (1 + L * 0.08 + this.pulseV * 0.05 + Math.sin(t * 2.2) * 0.012);
    this.core.scale.setScalar(s);

    const spd = 1 + this.think * 3.5 + L * 1.5;
    this.wire.rotation.x += dt * 0.25 * spd;
    this.wire.rotation.y += dt * 0.35 * spd;
    this.wire2.rotation.y -= dt * 0.18 * spd;
    this.wire2.rotation.z += dt * 0.12 * spd;
    this.halo.material.opacity = (0.15 + L * 0.1 + this.pulseV * 0.1) * life;
    this.halo2.material.opacity = 0.05 * life;
    for (const tr of this.tori) tr.spin.rotation.z += dt * tr.speed * spd;
    this.segA.rotation.z += dt * 0.12 * spd;
    this.segB.rotation.z -= dt * 0.2 * spd;
    this.ticks.rotation.z += dt * 0.03 * spd;
    this.thinkArcs.rotation.z -= dt * 4.5;
    this.thinkMat.opacity = this.think;
    this.flat.rotation.x = -0.18 + this.par.y * 0.05;
    this.emitter.rotation.z += dt * 0.25 * spd;

    const n = this.barCount;
    for (let i = 0; i < n; i++) {
      const a = i / n * Math.PI * 2;
      let v = 0.5 + 0.5 * Math.sin(a * 3 + t * 2.1) * Math.sin(a * 7 - t * 3.3);
      v = (0.35 + 0.65 * v) * (0.6 + 0.4 * Math.sin(t * 9 + i * 1.7));
      let target = 0.05 + 0.04 * Math.sin(t * 1.3 + i * 0.4) + L * v * 1.35;
      if (this.think > 0.01) target += this.think * Math.pow(Math.max(0, Math.cos(a - t * 3.2)), 8) * 0.7;
      this.barVals[i] += (target - this.barVals[i]) * k(target > this.barVals[i] ? 22 : 7);
      const h = 0.04 + this.barVals[i] * 0.95;
      const r = 1.62 + h / 2;
      this.dummy.position.set(Math.cos(a) * r, Math.sin(a) * r, 0);
      this.dummy.rotation.set(0, 0, a - Math.PI / 2);
      this.dummy.scale.set(1, h, 1);
      this.dummy.updateMatrix();
      this.bars.setMatrixAt(i, this.dummy.matrix);
    }
    this.bars.instanceMatrix.needsUpdate = true;
    this.bars.rotation.x = this.flat.rotation.x;

    for (const m of [this.partMat, this.dustMat, this.floorMat, this.beamMat]) {
      m.uniforms.uTime.value = t;
      m.uniforms.uColor.value.copy(this.color).multiplyScalar(life);
      if (m.uniforms.uAccent) m.uniforms.uAccent.value.copy(this.accent).multiplyScalar(life);
      if (m.uniforms.uLevel) m.uniforms.uLevel.value = L;
    }
    this.particles.rotation.y += dt * 0.06 * spd;
    this.particles.rotation.x = Math.sin(t * 0.1) * 0.2;

    this.par.x += (this.mouse.x - this.par.x) * k(2.5);
    this.par.y += (this.mouse.y - this.par.y) * k(2.5);
    const sway = Math.sin(t * 0.09) * 0.6;
    if (this.compact) {
      this.camera.position.set(Math.sin(t * 0.2) * 0.6, 0.9, 9.2 - L * 0.3);
      this.camera.lookAt(0, 0.75, 0);
    } else {
      this.camera.position.set(this.par.x * 1.6 + sway, 0.4 + this.par.y * 0.8 + Math.sin(t * 0.13) * 0.15, 11 - L * 0.4);
      this.camera.lookAt(this.look);
    }
    this.rig.rotation.y = this.par.x * 0.08;

    this.bloom.strength = (0.8 + L * 0.15 + this.pulseV * 0.15) * (0.6 + 0.4 * life);
    this.composer.render(dt);
  }
}
