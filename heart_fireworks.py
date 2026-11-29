import numpy as np
import moderngl
import glfw
W, H = 1280, 720
MR = 20
PR = 10000
TC = 2000
BC = MR * PR + TC + 500
SC = 15000
PART_VS = """
#version 330
in vec2 p;
in vec3 c;
in float s;
in float a;
in vec2 d;
in float t;
in float hold;
in float ph;
uniform vec2 res;
out vec3 v_c;
out float v_a;
out vec2 v_d;
out float v_t;
out float v_hold;
out float v_ph;
void main() {
vec2 ndc = p / res * 2.0 - 1.0;
ndc.y = -ndc.y;
gl_Position = vec4(ndc, 0.0, 1.0);
gl_PointSize = s;
v_c = c;
v_a = a;
v_d = d;
v_t = t;
v_hold = hold;
v_ph = ph;
}
"""
PART_FS = """
#version 330
in vec3 v_c;
in float v_a;
in vec2 v_d;
in float v_t;
in float v_hold;
in float v_ph;
out vec4 o;
float hash21(float p) {
vec2 pp = fract(vec2(p * 123.34, p * 456.21));
pp += dot(pp, pp + 45.32);
return fract(pp.x * pp.y);
}
void main() {
vec2 pc = gl_PointCoord * 2.0 - 1.0;
float dl = length(v_d);
float flash = 0.0;
if(v_t > v_hold){
    float freq = 8.0;
    flash = 0.65 * sin(v_t * freq + v_ph);
    flash = 0.5 + flash;
}
float h1 = hash21(v_ph + 13.7);
float h2 = hash21(v_ph + 71.3);
float period = 1.2 + h1 * 3.8;
float tw = mod(gl_FragCoord.w + v_t * 10.0, period);
float trig = h2 * 0.65;
float blink = smoothstep(trig, trig + 0.12, tw)
            * (1.0 - smoothstep(trig + 0.12, trig + 0.28, tw));
float twinkle = 0.3 + 0.7 * blink;
if (dl < 0.0001) {
    float d2 = dot(pc, pc);
    if (d2 > 1.0) discard;
    float soft = exp(-d2 * 4.0);
    vec3 base  = v_c * soft * v_a * twinkle;
    vec3 flash_col = v_c * flash * twinkle;
    o = vec4(base + flash_col, soft * v_a * twinkle);
} else {
    vec2 d = normalize(v_d);
    vec2 u = vec2(-d.y, d.x);
    float along = dot(pc, d);
    float across = dot(pc, u);
    float ln = 2.35;
    float wn = 0.46;
    float head = 1.0 + 0.65 * clamp(along, 0.0, 1.0);
    ln *= head;
    wn *= mix(1.0, 1.6, clamp(along,0.0,1.0));
    float ell = (along * along) / (ln * ln)
              + (across * across) / (wn * wn);
    if (ell > 1.0) discard;
    float edge = 1.0 - smoothstep(0.0, 1.0, ell);
    float head_boost = pow( clamp(along, 0.0, 1.0), 0.25 ) * 2.8;
    float soft = mix(0.35, 1.0, 1.0);
    float alpha = soft * v_a * (0.35 + 0.9 * head_boost) * twinkle;
    vec3 base = v_c * alpha;
    vec3 flash_col = v_c * flash * 1.3 * twinkle;
    o = vec4(base + flash_col, alpha);
}
}
"""
QUAD_VS = """
#version 330
in vec2 p;
out vec2 uv;
void main() {
uv = p * 0.5 + 0.5;
gl_Position = vec4(p, 0.0, 1.0);
}
"""
FADE_FS = """
#version 330
uniform sampler2D tex;
uniform float fade;
in vec2 uv;
out vec4 o;
void main() {
o = texture(tex, uv) * fade;
}
"""
POST_FS = """
#version 330
uniform sampler2D tex;
uniform vec2 res;
uniform float time;
uniform float burst;
uniform vec2 burst_p;
in vec2 uv;
out vec4 o;
float hash21(vec2 p) {
p = fract(p * vec2(123.34, 456.21));
p += dot(p, p + 45.32);
return fract(p.x * p.y);
}
void main() {
vec3 acc = texture(tex, uv).rgb;
vec3 top_bg = vec3(0.005, 0.010, 0.045);
vec3 bot_bg = vec3(0.000, 0.002, 0.015);
vec3 bg = mix(top_bg, bot_bg, uv.y);
bg += vec3(0.06, 0.025, 0.012) * smoothstep(0.4, 0.0, uv.y);
float asp = res.x / res.y;
vec2 sp = uv * vec2(asp * 90.0, 90.0);
vec2 id = floor(sp);
float sh = hash21(id + vec2(13.7, 71.3));
if (sh > 0.9965) {
    float star = exp(-length(fract(sp) - 0.5) * 9.0);
    float h1 = hash21(id);
    float h2 = hash21(id + vec2(9.2, -3.1));
    float period = 1.2 + h1 * 3.8;
    float tw = mod(time, period);
    float trig = h2 * 0.65;
    float blink = smoothstep(trig, trig + 0.12, tw)
                * (1.0 - smoothstep(trig + 0.12, trig + 0.28, tw));
    float twinkle = 0.3 + 0.7 * blink;
    bg += vec3(0.65, 0.78, 1.0) * star * twinkle;
}
vec3 col = bg + acc;
if(burst > 0.001){
    float d = length(uv - burst_p);
    float r = 0.10;
    float fall = 1.0 - smoothstep(0.0, r, d);
    fall = pow(fall, 1.8);
    vec3 core = vec3(1.0, 1.0, 0.85);
    vec3 inner = vec3(1.0, 0.72, 0.22);
    vec3 outer = vec3(1.0, 0.32, 0.07);
    vec3 fire = mix(outer, inner, smoothstep(0.55, 0.85, fall));
    fire = mix(fire, core, smoothstep(0.8, 1.0, fall));
    col += fire * burst;
}
col = col / (1.0 + col * 0.18);
col = pow(col, vec3(1.0 / 1.15));
vec2 q = uv - 0.5;
col *= 1.0 - dot(q, q) * 0.4;
o = vec4(col, 1.0);
}
"""
PAL = np.array([
[[1.0, 0.30, 0.30], [1.0, 0.15, 0.15], [0.9, 0.05, 0.05], [0.45, 0.02, 0.02]],
[[1.0, 0.92, 0.55], [1.0, 0.78, 0.26], [1.0, 0.52, 0.08], [0.65, 0.20, 0.02]],
[[1.0, 0.92, 0.45], [1.0, 0.68, 0.22], [1.0, 0.35, 0.08], [0.6, 0.12, 0.03]],
[[0.7, 0.92, 1.0], [0.3, 0.72, 1.0], [0.1, 0.45, 1.0], [0.05, 0.12, 0.55]],
[[0.65, 1.0, 0.65], [0.2, 1.0, 0.3], [0.05, 0.85, 0.2], [0.02, 0.35, 0.06]],
[[1.0, 0.75, 1.0], [0.85, 0.35, 1.0], [0.55, 0.1, 0.95], [0.22, 0.02, 0.45]],
], dtype='f4')
class Pool:
    def __init__(self, cap):
        self.cap = cap
        self.p = np.zeros((cap, 2), 'f4')
        self.v = np.zeros((cap, 2), 'f4')
        self.life = np.zeros(cap, 'f4')
        self.mlife = np.ones(cap, 'f4')
        self.c = np.zeros((cap, 3), 'f4')
        self.s = np.zeros(cap, 'f4')
        self.sgrow = np.zeros(cap, 'f4')
        self.smk_t = np.zeros(cap, 'f4')
        self.age = np.zeros(cap, 'f4')
        self.hold = np.zeros(cap, 'f4')
        self.ph = np.zeros(cap, 'f4')
        self.static = np.zeros(cap, bool)
        self.hc = np.zeros((cap,2), 'f4')
        self.hoff = np.zeros((cap,2), 'f4')
        self.can_sec = np.zeros(cap, bool)
        self.sec_t = np.zeros(cap, 'f4')
        self.sec_p = np.zeros((cap,2), 'f4')
        self.is_msg = np.zeros(cap, bool)
        self.msg_tgt = np.zeros((cap,2), 'f4')
        self.msg_pal = np.zeros(cap, np.int32)
        self.msg_scl = np.zeros(cap, 'f4')
        self.head = 0
    def alloc(self, cnt):
        idx = (np.arange(cnt) + self.head) % self.cap
        self.head = (self.head + cnt) % self.cap
        return idx
    def alive(self):
        return self.life > 0
    def tick(self, dt, grav=130.0, damp=1.5):
        mask = self.alive()
        if not np.any(mask):
            return
        st_mask = mask & self.static
        dyn_mask = mask & ~self.static
        self.age[st_mask] += dt
        self.v[st_mask] = 0.0
        self.age[dyn_mask] += dt
        hold_mask = dyn_mask & (self.age < self.hold)
        free_mask = dyn_mask & ~hold_mask
        if np.any(hold_mask):
            t = self.age[hold_mask] / self.hold[hold_mask]
            scl = 1.0 + t * 1.3
            self.p[hold_mask] = self.hc[hold_mask] + self.hoff[hold_mask] * scl[:, None]
        if np.any(free_mask):
            self.v[free_mask,1] += grav * dt
            self.v[free_mask] *= np.exp(-damp * dt)
            self.p[free_mask] += self.v[free_mask] * dt
        self.life[dyn_mask] -= dt
def sample_heart(n, outline=False, side=0):
    out = []
    if outline:
        if side == -1:
            ts = np.linspace(np.pi/2, 3*np.pi/2, n, endpoint=False)
        elif side == 1:
            ts = np.concatenate([
                np.linspace(3*np.pi/2, 2*np.pi, n//2, endpoint=False),
                np.linspace(0, np.pi/2, n - n//2, endpoint=False)
            ])
        else:
            ts = np.linspace(0, 2*np.pi, n, endpoint=False)
        for t in ts:
            x = 16 * (np.sin(t)**3)
            y = -(13*np.cos(t) - 5*np.cos(2*t) - 2*np.cos(3*t) - np.cos(4*t))
            out.append([x,y])
    else:
        while len(out) < n:
            t = np.random.uniform(0, 2*np.pi)
            x = 16 * (np.sin(t)**3)
            y = -(13*np.cos(t) - 5*np.cos(2*t) - 2*np.cos(3*t) - np.cos(4*t))
            if side == -1 and x >= 0:
                continue
            if side == 1 and x <= 0:
                continue
            s = np.random.uniform(0,0.45) if np.random.random() < 0.35 else np.random.uniform(0,1.0)
            out.append([x*s, y*s])
    return np.array(out[:n])
def main():
    if not glfw.init():
        return
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR,3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR,3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    glfw.window_hint(glfw.RESIZABLE, glfw.FALSE)
    win = glfw.create_window(W, H, "heart fireworks", None, None)
    if not win:
        glfw.terminate()
        return
    glfw.make_context_current(win)
    glfw.swap_interval(1)
    ctx = moderngl.create_context()
    ctx.enable(moderngl.PROGRAM_POINT_SIZE)
    part_prog = ctx.program(vertex_shader=PART_VS, fragment_shader=PART_FS)
    part_prog['res'].value = (float(W), float(H))
    stride = '2f 3f 1f 1f 2f 1f 1f 1f'
    vbo_p = ctx.buffer(reserve=BC * 12 * 4)
    vao_p = ctx.vertex_array(part_prog, [(vbo_p, stride,
        'p','c','s','a','d','t','hold','ph')])
    vbo_smk = ctx.buffer(reserve=SC * 12 * 4)
    vao_smk = ctx.vertex_array(part_prog, [(vbo_smk, stride,
        'p','c','s','a','d','t','hold','ph')])
    ta = ctx.texture((W,H),4,dtype='f4')
    tb = ctx.texture((W,H),4,dtype='f4')
    fba = ctx.framebuffer(color_attachments=[ta])
    fbb = ctx.framebuffer(color_attachments=[tb])
    fba.clear(0,0,0,0)
    fbb.clear(0,0,0,0)
    quad_buf = ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1], dtype='f4').tobytes())
    fade_prog = ctx.program(vertex_shader=QUAD_VS, fragment_shader=FADE_FS)
    fade_vao = ctx.vertex_array(fade_prog, [(quad_buf, '2f', 'p')])
    post_prog = ctx.program(vertex_shader=QUAD_VS, fragment_shader=POST_FS)
    post_prog['res'].value = (float(W), float(H))
    post_vao = ctx.vertex_array(post_prog, [(quad_buf, '2f', 'p')])
    p_pool = Pool(BC)
    smk_pool = Pool(SC)
    rocket_on = np.zeros(MR, bool)
    rocket_p = np.zeros((MR,2), 'f4')
    rocket_st = np.zeros((MR,2), 'f4')
    rocket_tgt = np.zeros((MR,2), 'f4')
    rocket_pal = np.zeros(MR, 'i4')
    rocket_scl = np.ones(MR, 'f4')
    rocket_dur = np.ones(MR, 'f4')
    rocket_t = np.zeros(MR, 'f4')
    burst = 0.0
    burst_uv = np.array([0.5,0.5], dtype='f4')
    burst_decay = 10.0
    wait = 0.8
    serial_t = 0.0
    can_launch = True
    first_launch = True
    def sec_boom(center, scl, pal_idx):
        nonlocal burst, burst_uv
        burst = 0.55
        burst_uv = np.array([center[0]/W, 1.0 - center[1]/H], dtype='f4')
        n = 200
        idx = p_pool.alloc(n)
        pts = sample_heart(n, outline=True) * 0.05 * scl
        p_pool.hc[idx] = center
        p_pool.hoff[idx] = pts
        p_pool.p[idx] = center + pts
        l = np.linalg.norm(pts, axis=1)
        lmax = max(l.max(), 1e-6)
        nr = l / lmax
        spd = 120.0 * (nr**1.4) * np.random.uniform(0.9,1.1,n)
        dirs = pts / (l[:,None] + 1e-6)
        p_pool.v[idx] = dirs * spd[:,None] + np.random.randn(n,2)*3.0
        p_pool.life[idx] = np.random.uniform(4.2,5.5,n)
        p_pool.mlife[idx] = p_pool.life[idx]
        p_pool.c[idx] = PAL[pal_idx,2]
        p_pool.s[idx] = 1.0
        p_pool.sgrow[idx] = 0.8
        p_pool.smk_t[idx] = np.random.uniform(0.0,0.07,n)
        p_pool.hold[idx] = np.random.uniform(0.3,0.5,n)
        p_pool.ph[idx] = np.random.uniform(0,np.pi*2,n)
        p_pool.can_sec[idx] = False
        p_pool.is_msg[idx] = False
    def boom(slot):
        nonlocal burst, burst_uv
        c = rocket_p[slot].copy()
        scl = rocket_scl[slot]
        pal_idx = rocket_pal[slot]
        burst = 1.6
        burst_uv = np.array([c[0]/W, 1.0 - c[1]/H], dtype='f4')
        idx = p_pool.alloc(PR)
        pts = sample_heart(PR, outline=False) * 5 * scl
        p_pool.hc[idx] = c
        p_pool.hoff[idx] = pts
        p_pool.p[idx] = c + pts
        l = np.linalg.norm(pts, axis=1)
        lmax = max(l.max(), 1e-6)
        nr = l / lmax
        spd = 150.0 * (nr**1.6) * np.random.uniform(0.9,1.1,PR)
        dirs = pts / (l[:,None] + 1e-6)
        p_pool.v[idx] = dirs * spd[:,None] + np.random.randn(PR,2)*5.0
        p_pool.life[idx] = np.random.uniform(3.0,4.0,PR)
        p_pool.mlife[idx] = p_pool.life[idx]
        p_pool.c[idx] = PAL[pal_idx,2]
        p_pool.s[idx] = 2.4 - 0.8*(1.0-nr)
        p_pool.sgrow[idx] = 2.2
        p_pool.smk_t[idx] = np.random.uniform(0.0,0.07,PR)
        p_pool.hold[idx] = np.random.uniform(0.45,0.75,PR)
        p_pool.ph[idx] = np.random.uniform(0,np.pi*2,PR)
        p_pool.can_sec[idx] = False
        p_pool.is_msg[idx] = False
        n_sec = 16
        n_l = n_sec//2
        n_r = n_sec - n_l
        spread = 550 * scl
        th_l = np.random.uniform(np.pi*0.6, np.pi*1.4, n_l)
        r_l = np.random.uniform(spread*0.35, spread, n_l)
        p_l = c + np.stack([np.cos(th_l), np.sin(th_l)], axis=1) * r_l[:,None]
        th_r = np.random.uniform(-np.pi*0.4, np.pi*0.4, n_r)
        r_r = np.random.uniform(spread*0.35, spread, n_r)
        p_r = c + np.stack([np.cos(th_r), np.sin(th_r)], axis=1) * r_r[:,None]
        all_sec = np.concatenate([p_l,p_r])
        midx = p_pool.alloc(n_sec)
        p_pool.p[midx] = c
        p_pool.msg_tgt[midx] = all_sec
        p_pool.msg_pal[midx] = np.random.randint(0,6,size=n_sec)
        p_pool.msg_scl[midx] = np.random.uniform(0.12,0.22,n_sec)
        p_pool.is_msg[midx] = True
        d = all_sec - c
        dist = np.linalg.norm(d, axis=1)
        d = d / (dist[:,None] + 1e-6)
        p_pool.v[midx] = d * 380.0
        p_pool.life[midx] = 3.0
        p_pool.mlife[midx] = 3.0
        p_pool.c[midx] = PAL[pal_idx,1]
        p_pool.s[midx] = 2.2
        p_pool.sgrow[midx] = 0.0
        p_pool.smk_t[midx] = 0.05
        p_pool.hold[midx] = 0.0
        p_pool.ph[midx] = np.random.uniform(0,np.pi*2,n_sec)
        p_pool.can_sec[midx] = False
    def fire(slot):
        nonlocal first_launch
        cx, cy = W/2, H+20
        cy_tgt = H * np.random.uniform(0.22,0.40)
        rocket_st[slot] = [cx, cy]
        rocket_p[slot] = [cx, cy]
        rocket_tgt[slot] = [cx, cy_tgt]
        rocket_dur[slot] = 1.1
        rocket_t[slot] = 0.0
        if first_launch:
            rocket_pal[slot] = 2
            first_launch = False
        else:
            rocket_pal[slot] = np.random.randint(0,6)
        rocket_scl[slot] = np.random.uniform(0.85,1.15)
        rocket_on[slot] = True
    last = glfw.get_time()
    while not glfw.window_should_close(win):
        now = glfw.get_time()
        dt = min(now-last, 0.05)
        last = now
        if glfw.get_key(win, glfw.KEY_ESCAPE) == glfw.PRESS:
            break
        burst *= np.exp(-burst_decay * dt)
        if can_launch:
            free = np.where(~rocket_on)[0]
            if len(free) > 0:
                fire(free[0])
                can_launch = False
        else:
            any_alive = np.any(p_pool.alive()) or np.any(smk_pool.alive())
            if not any_alive and burst < 0.001:
                serial_t -= dt
                if serial_t <= 0:
                    can_launch = True
                    serial_t = wait
        for slot in np.where(rocket_on)[0]:
            rocket_t[slot] += dt
            if rocket_t[slot] >= rocket_dur[slot]:
                boom(slot)
                rocket_on[slot] = False
            else:
                f = rocket_t[slot] / rocket_dur[slot]
                e = 1.0 - (1.0-f)**1.7
                rocket_p[slot] = rocket_st[slot] + (rocket_tgt[slot]-rocket_st[slot])*e
                ti = p_pool.alloc(4)
                p_pool.p[ti] = rocket_p[slot] + np.random.randn(4,2)*2.5
                p_pool.v[ti] = np.random.randn(4,2)*15
                p_pool.v[ti,1] += 40
                p_pool.life[ti] = 0.5
                p_pool.mlife[ti] = 0.5
                p_pool.c[ti] = PAL[rocket_pal[slot],2]
                p_pool.s[ti] = 1.4
                p_pool.sgrow[ti] = 1.0
                p_pool.smk_t[ti] = 999.0
                p_pool.hold[ti] = 0.0
                p_pool.ph[ti] = np.random.uniform(0,np.pi*2,4)
                p_pool.can_sec[ti] = False
                p_pool.is_msg[ti] = False
        p_pool.tick(dt, grav=30.0, damp=0.94)
        alive_idx = np.where(p_pool.alive())[0]
        if len(alive_idx):
            msg_idx = alive_idx[p_pool.is_msg[alive_idx]]
            if len(msg_idx):
                dists = np.linalg.norm(p_pool.p[msg_idx] - p_pool.msg_tgt[msg_idx], axis=1)
                arrive = msg_idx[dists < 25.0]
                for pid in arrive:
                    sec_boom(p_pool.msg_tgt[pid], p_pool.msg_scl[pid], p_pool.msg_pal[pid])
                    p_pool.life[pid] = 0.0
                    p_pool.is_msg[pid] = False
            t_ratio = 1.0 - p_pool.life[alive_idx] / p_pool.mlife[alive_idx]
            sec_cand = alive_idx[p_pool.can_sec[alive_idx] & (t_ratio >= p_pool.sec_t[alive_idx])]
            for pid in sec_cand:
                sec_boom(p_pool.sec_p[pid], np.random.uniform(0.12,0.22), np.random.randint(0,6))
            p_pool.life[sec_cand] = 0.0
            p_pool.can_sec[sec_cand] = False
        wind_x, wind_y = 6.0, -4.0
        live_mask = p_pool.alive()
        if np.any(live_mask):
            p_pool.smk_t[live_mask] -= dt
            spawn = np.where(live_mask & (p_pool.smk_t <= 0))[0]
            n_sp = len(spawn)
            if n_sp>0:
                sidx = smk_pool.alloc(n_sp)
                pv = p_pool.v[spawn]
                pp = p_pool.p[spawn]
                nv = pv * 0.6
                nv[:,0] += wind_x
                nv[:,1] += wind_y -9.0 - np.random.rand(n_sp)*5.0
                nv += np.random.randn(n_sp,2)*6.0
                smk_pool.p[sidx] = pp + np.random.randn(n_sp,2)*2.0
                smk_pool.v[sidx] = nv
                smk_pool.life[sidx] = np.random.uniform(1.4,2.2,n_sp)
                smk_pool.mlife[sidx] = smk_pool.life[sidx]
                smk_pool.c[sidx] = np.array([0.025,0.020,0.035], 'f4')
                smk_pool.hold[sidx] = 0.2
                smk_pool.ph[sidx] = np.random.uniform(0,np.pi*2,n_sp)
                p_pool.smk_t[spawn] = np.random.uniform(0.15,0.32,n_sp)
        smk_pool.tick(dt, grav=20.0, damp=0.45)
        fbb.use()
        ta.use(0)
        fade_prog['tex'].value = 0
        fade_prog['fade'].value = float(np.exp(-3.2 * dt))
        ctx.disable(moderngl.BLEND)
        fade_vao.render(moderngl.TRIANGLE_STRIP,4)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE
        s_idx = np.where(smk_pool.alive())[0]
        n_s = len(s_idx)
        if n_s>0:
            tn = 1.0 - smk_pool.life[s_idx]/smk_pool.mlife[s_idx]
            hn = smk_pool.hold[s_idx]/smk_pool.mlife[s_idx]
            mask = tn < 0.4
            sz = np.where(mask, 18.0 + tn*30.0, 30.0 + (tn-0.4)*80.0)
            a = np.exp(-tn*2.0)*0.022 + 0.004
            data = np.zeros((n_s,12),'f4')
            data[:,:2] = smk_pool.p[s_idx]
            data[:,2:5] = smk_pool.c[s_idx]
            data[:,5] = sz
            data[:,6] = a
            data[:,7:9] = 0
            data[:,9] = tn
            data[:,10] = hn
            data[:,11] = smk_pool.ph[s_idx]
            vbo_smk.write(data.tobytes())
            vao_smk.render(moderngl.POINTS, n_s)
        a_idx = np.where(p_pool.alive())[0]
        n_a = len(a_idx)
        if n_a>0:
            tn = 1.0 - p_pool.life[a_idx]/p_pool.mlife[a_idx]
            hn = p_pool.hold[a_idx]/p_pool.mlife[a_idx]
            sz = p_pool.s[a_idx] + tn * p_pool.sgrow[a_idx]
            v = p_pool.v[a_idx]
            vm = np.hypot(v[:,0],v[:,1])
            nz = vm>0.01
            dx = np.where(nz, v[:,0]/vm, 0)
            dy = np.where(nz, v[:,1]/vm, 0)
            data = np.zeros((n_a,12),'f4')
            data[:,:2] = p_pool.p[a_idx]
            data[:,2:5] = p_pool.c[a_idx]
            data[:,5] = sz
            data[:,6] = 1.0
            data[:,7] = dx
            data[:,8] = dy
            data[:,9] = tn
            data[:,10] = hn
            data[:,11] = p_pool.ph[a_idx]
            vbo_p.write(data.tobytes())
            vao_p.render(moderngl.POINTS, n_a)
        ta, tb = tb, ta
        fba, fbb = fbb, fba
        ctx.screen.use()
        ctx.disable(moderngl.BLEND)
        ta.use(0)
        post_prog['tex'].value = 0
        post_prog['time'].value = now
        post_prog['burst'].value = float(burst)
        post_prog['burst_p'].value = tuple(burst_uv)
        post_vao.render(moderngl.TRIANGLE_STRIP,4)
        glfw.swap_buffers(win)
        glfw.poll_events()
    glfw.terminate()
if __name__ == "__main__":
    main()

