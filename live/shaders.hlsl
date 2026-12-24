// Everything the live program draws. World units are meters, Z up, the camera looks toward +Y.
cbuffer Frame : register(b0) {
    float4x4 viewProj;
    float4 C0, F0, R0, U0;      // the camera the layers were rendered from. F0.w, R0.w: half width and height of its view
    float4 C1, F1, R1, U1;      // the camera now. C1.w: time in seconds. F1.w, R1.w: half width and height of the view
    float4 light;               // x lightning, y candle, z moon, w mosque glow
    float4 air;                 // x rain, y fog, z wind strength, w wind phase
    float4 screen;              // size in pixels, 1/size
    float4 glassBox;            // window glass: x0, z0, width, height
    float4 clockAt, clockSize;  // center of the clock face; w: digits HHMM
    float4 flameAt, steamAt, incenseAt, ledAt;
    float4 skyMix;              // cloud frames: x first, y second, z blend, w lightning side
    float4 calendarDay;         // center of today's circle in page coordinates, z radius
    float4 leafLight[8], leafTint[8];
    float4 car[4];              // position and heading of each moving car. w < -50: away
    float4 daySky;              // color of the light from the sky, w: 0 night to 1 day
    float4 sunTone;             // color and strength of direct sunlight, w: clouds 0 to 1
    float4 sunWay;              // toward the sun, w: blend between the two saved suns
    float4 lamps;               // x street lamps and lit windows, y LED strips, z desk lamp, w candle
    float4 snowy;               // x falling, y lying, z mist on the glass, w glow of dusk
    float4 plant[3];            // foot of what can sway: x, y, z, half width
    float4 sway;                // how far each of the three leans now, w: how fast the wiped glass mists over
    float4 note[9];             // which text hangs in each frame: before, now, fade
    float4 thing[12];           // loose things: x, y, height of its underside above the desk, 1 seen
    float4 thingBox[12];        // half size, cosine and sine of its turn
    float4 thingMore[12];       // height, strength of its shadow, glow under the pointer
    float4 thingHome[12];       // first place x, y
    float4 bone[15];            // five joints of the arm, three rows each
    float4 lampAt;              // the desk lamp, w: height of the desk
    float4 mapBox;              // corner and size of the light map on the desk
    float4 lampSuns;            // layers of the light map that hold the two saved suns
    float4 hand;                // the pointer on the desk: x, y, z, and how lively it moves
    float4 board;               // lights of the PLC: x RUN blink, y data flicker, z inputs, w outputs
};
SamplerState Linear : register(s0);
SamplerState Point : register(s1);
SamplerState Wrap : register(s2);
SamplerState Slanted : register(s3);

struct Full { float4 pos : SV_Position; float2 uv : TEXCOORD0; };
Full VSFull(uint id : SV_VertexID) {
    Full o;
    o.uv = float2((id << 1) & 2, id & 2);
    o.pos = float4(o.uv * float2(2, -2) + float2(-1, 1), 0, 1);
    return o;
}

float hash1(float n) { return frac(sin(n * 127.1) * 43758.5453); }
float2 hash2(float n) { return frac(sin(float2(n * 127.1, n * 311.7)) * 43758.5453); }
float hash21(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
float3 ray(float2 uv) { return F1.xyz + R1.xyz * (uv.x * 2 - 1) * F1.w + U1.xyz * (1 - 2 * uv.y) * R1.w; }

// Where in the saved picture is the thing we now see at uv? Follows the depth, so near things shift more than far ones.
float2 follow(float2 uv, Texture2D<float> depth, out float z0) {
    float3 d = ray(uv), delta = C1.xyz - C0.xyz;
    float df = dot(d, F0.xyz), off = dot(delta, F0.xyz);
    float2 p = uv;
    z0 = 2;
    [unroll] for (int i = 0; i < 4; i++) {
        float3 v = delta + d * ((z0 - off) / df);
        p = float2(0.5 + 0.5 * dot(v, R0.xyz) / z0 / F0.w, 0.5 - 0.5 * dot(v, U0.xyz) / z0 / R0.w);
        z0 = depth.SampleLevel(Linear, p, 0);
    }
    return p;
}
float3 worldAt(float2 uv, float z0) {
    float3 d = ray(uv);
    return C1.xyz + d * ((z0 - dot(C1.xyz - C0.xyz, F0.xyz)) / dot(d, F0.xyz));
}
float deviceDepth(float3 p) { float4 c = mul(viewProj, float4(p, 1)); return saturate(c.z / c.w); }

// Night fog that thickens with distance and lies in the valley. Same numbers as the renderer.
float2 fogAt(float3 p) {  // how much, and how low in the valley
    float far = max(distance(p, C1.xyz) - 24, 0), low = min(exp(-0.16 * (p.z + 10)), 2.2);
    return float2(1 - exp(-(far * (low * 0.0030 + 0.0021) + far * far * 1.05e-5)), min(low, 1) * exp(-0.012 * far));
}
float3 fogColor(float low) {
    float3 night = lerp(float3(0.0200, 0.0275, 0.0450), float3(0.0560, 0.0375, 0.0245), low * lamps.x);
    float3 day = daySky.rgb * (0.50 - 0.06 * sunTone.w) + sunTone.rgb * 0.05;
    return lerp(night, day, daySky.w) + snowy.y * (0.006 * lamps.x + 0.05 * daySky.w * daySky.rgb);
}
float3 intoFog(float3 c, float3 p) { float2 f = fogAt(p); return lerp(c, fogColor(f.y), f.x); }

// ------------------------------------------------------------------ outside
Texture2D outStatic : register(t0);
Texture2D outRooms : register(t1);
Texture2D outMosque : register(t2);
Texture2D outNight : register(t3);
Texture2D outFlash : register(t4);
Texture2D outData : register(t5);
Texture2D<float> outDepth : register(t6);
Texture2DArray clouds : register(t7);
Texture2D noiseTex : register(t8);
Texture2D outDay : register(t17);
Texture2D outSunA : register(t18);
Texture2D outSunB : register(t19);
Texture2D outColor : register(t20);  // what color each surface has, before any light

float3 skyColor(float3 d) {
    d = normalize(d);
    float az = degrees(atan2(d.x, d.y)), el = degrees(asin(d.z));
    float2 uv = float2((az + 24) / 66, 1 - (el + 2) / 27);
    float3 a = clouds.SampleLevel(Linear, float3(uv, skyMix.x), 0).rgb, b = clouds.SampleLevel(Linear, float3(uv, skyMix.y), 0).rgb;
    float3 c = lerp(a, b, skyMix.z);
    float3 base = (pow(max(c, 0), 1.35) + float3(0.010, 0.014, 0.026)) * 0.30 * light.z * (1 - daySky.w);
    if (daySky.w > 0) {
        float pattern = saturate(pow(dot(c, float3(0.2126, 0.7152, 0.0722)) * 7, 0.55)), facing = saturate(dot(normalize(float3(d.xy, 0.0001)), normalize(float3(sunWay.xy, 0.0001))) * 0.5 + 0.5);
        float3 clear = lerp(float3(0.40, 0.60, 0.90), float3(0.09, 0.24, 0.62), smoothstep(-2, 34, el)) * 1.02;
        clear = lerp(clear, lerp(float3(0.80, 0.42, 0.36), float3(1.35, 0.50, 0.13), pow(facing, 2)) * (0.60 + 0.6 * facing), snowy.w * exp(-max(el, 0) / 13));  // the horizon glows at dusk
        float near = saturate(dot(d, sunWay.xyz));
        clear += sunTone.rgb * (0.10 * pow(near, 12) + 0.35 * pow(near, 160)) + sunTone.rgb * 9 * smoothstep(0.99965, 0.99985, near) * (1 - sunTone.w);
        float3 dull = lerp(float3(0.50, 0.55, 0.62), float3(0.80, 0.83, 0.88), pattern) * (0.90 - 0.34 * sunTone.w * (1 - 0.6 * snowy.x)), white = lerp(dull, float3(1.0, 0.98, 0.95) + sunTone.rgb * 0.25 * pow(near, 6), saturate(1.6 - 1.6 * sunTone.w));
        white = lerp(white, white * float3(1.22, 0.66, 0.46), snowy.w * 0.85);
        float covered = smoothstep(1.02 - sunTone.w * 1.10, 1.45 - sunTone.w * 1.10, pattern + 0.12);
        base += lerp(clear, white, covered) * daySky.w * (0.35 + 0.65 * daySky.w);
    }
    float2 from = uv - float2(0.25 + 0.5 * skyMix.w, 0.62);  // lightning glows inside the clouds
    base += (0.20 + 9 * c) * float3(0.62, 0.74, 1.0) * light.x * (0.10 + 0.9 * exp(-dot(from * float2(2.6, 3.2), from * float2(2.6, 3.2)) * 3));
    return base;
}

struct Deep { float4 color : SV_Target; float depth : SV_Depth; };
Deep PSOutside(Full i) {
    float z;
    float2 p = follow(i.uv, outDepth, z);
    float4 data = outData.SampleLevel(Point, p, 0);
    float kind = data.z, t = C1.w;
    float3 world = worldAt(i.uv, z);
    if (kind > 0.12 && kind < 0.30) {  // hedges, ivy and the far forest stir in the wind
        float2 n = noiseTex.SampleLevel(Wrap, world.xz * 0.045 + float2(t * 0.055, t * 0.013), 0).rg - 0.5;
        float2 q = p + n * float2(0.0030, 0.0013) * air.z * saturate(60 / z);
        if (outData.SampleLevel(Point, q, 0).z < 0.62) p = q;
    }
    if (kind > 0.45 && kind < 0.60) {  // rain rings trouble the reflections on the wet street
        float2 n = noiseTex.SampleLevel(Wrap, world.xy * 0.55 + float2(t * 0.31, -t * 0.27), 0).rg - 0.5;
        n += noiseTex.SampleLevel(Wrap, world.xy * 1.3 - float2(t * 0.62, t * 0.44), 0).rg - 0.5;
        p.y += n.y * 0.0040 * (0.3 + air.x), p.x += n.x * 0.0012;
    }
    float3 rooms = outRooms.SampleLevel(Linear, p, 0).rgb;
    if (kind > 0.68 && kind < 0.78) {
        float seed = data.x * 97.3, beat = t / (140 + 260 * hash1(seed)) + hash1(seed + 3);
        float was = step(0.13, hash1(floor(beat) + seed * 7)), now = step(0.13, hash1(floor(beat) + 1 + seed * 7));
        float on = lerp(was, now, smoothstep(0.985, 1, frac(beat)));  // now and then someone switches a light
        if (kind < 0.72) on = 1;
        rooms *= lerp(0.045, 1, on) * lerp(hash1(seed + 5) < 0.12 || kind < 0.72 ? 0.35 : 0.02, 1, smoothstep(hash1(seed + 8) * 0.7, hash1(seed + 8) * 0.7 + 0.3, lamps.x));  // each family switches on in its own time
    }
    float3 c = outStatic.SampleLevel(Linear, p, 0).rgb * lamps.x + rooms + outMosque.SampleLevel(Linear, p, 0).rgb * light.w * max(lamps.x, 0.10 * (light.w > 1.05)) + outNight.SampleLevel(Linear, p, 0).rgb * light.z * (1 - daySky.w);
    [branch] if (light.x > 0) c += outFlash.SampleLevel(Linear, p, 0).rgb * light.x;
    float3 open = 0;
    [branch] if (daySky.w > 0 || snowy.y > 0) open = outDay.SampleLevel(Linear, p, 0).rgb;
    [branch] if (daySky.w > 0) {
        float passing = lerp(1, smoothstep(0.36, 0.62, noiseTex.SampleLevel(Wrap, world.xy * 0.0065 + float2(t * 0.0075 * air.z, t * 0.002), 0).r), saturate(4 * sunTone.w * (1 - sunTone.w)));  // shadows of clouds
        c += open * daySky.rgb * 1.12 * daySky.w + lerp(outSunA.SampleLevel(Linear, p, 0).rgb, outSunB.SampleLevel(Linear, p, 0).rgb, sunWay.w) * sunTone.rgb * passing;
    }
    [branch] if (snowy.y > 0.002 && kind < 0.66 && !(kind > 0.02 && kind < 0.08)) {  // snow: the same light on a white surface
        float3 color = max(outColor.SampleLevel(Linear, p, 0).rgb, 0.004);
        float sky = dot(open, 0.3333) / dot(color, 0.3333);
        float3 falls = c / max(color, 0.018);  // the light that reaches this place, whatever color it is
        float most = max(falls.r, max(falls.g, falls.b)), limit = lerp(0.42, 1.55, daySky.w);
        falls = lerp(dot(falls, float3(0.40, 0.35, 0.25)), falls, 0.30) * (most > limit ? (limit + (1 - limit / most) * limit * 0.5) / most : 1);
        float n = noiseTex.SampleLevel(Wrap, world.xy * 0.11 + world.z * 0.07, 0).r * 0.6 + noiseTex.SampleLevel(Wrap, world.xy * 0.63, 0).g * 0.4;
        float lies = smoothstep(1.02 - snowy.y * 0.92, 1.42 - snowy.y * 0.92, data.y * (0.62 + 0.76 * n)) * smoothstep(0.10, 0.42, sky);
        if (kind > 0.45 && kind < 0.60) {  // cars keep two dark tracks open on the street
            float lane = min(abs(world.y - 27.6), abs(world.y - 30.6)), track = smoothstep(0.24, 0.42, abs(lane - 0.78));
            lies *= world.y > 25.8 && world.y < 33 ? 0.30 + 0.70 * track : 0.9;
        }
        c = lerp(c, falls * float3(0.76, 0.80, 0.86), lies * (1 - 0.12 * n));
    }
    if (!(kind > 0.02 && kind < 0.08)) { float2 f = fogAt(world); c += f.x * fogColor(f.y); }
    Deep o;
    if (kind > 0.02 && kind < 0.08) c = skyColor(ray(i.uv)), o.depth = 0.99999;
    else o.depth = deviceDepth(world);
    o.color = float4(c, 1);
    return o;
}

// ------------------------------------------------------------------ maples: every leaf swings around its own branch
struct Leaf { float3 at; float size; float3 across; float tint; float3 along; float seed; float3 pivot; float flex; float phase; float3 pad; };
StructuredBuffer<Leaf> leaves : register(t10);
Texture2D leafShape : register(t11);
struct LeafV { float4 pos : SV_Position; float2 uv : TEXCOORD0; float3 color : COLOR; };

static const float2 QUAD[6] = {float2(-1, -1), float2(1, -1), float2(1, 1), float2(-1, -1), float2(1, 1), float2(-1, 1)};
float3 autumn(float tint, float s) {
    float3 a, b, c;
    if (tint < 0.5) a = float3(0.16, 0.012, 0.010), b = float3(0.34, 0.030, 0.012), c = float3(0.54, 0.14, 0.02);
    else if (tint < 1.5) a = float3(0.30, 0.040, 0.010), b = float3(0.52, 0.115, 0.016), c = float3(0.62, 0.20, 0.028);
    else a = float3(0.46, 0.14, 0.018), b = float3(0.64, 0.30, 0.035), c = float3(0.58, 0.38, 0.07);
    float3 leaf = s < 0.5 ? lerp(a, b, s * 2) : lerp(b, c, s * 2 - 1);
    return lerp(leaf, float3(0.72, 0.76, 0.82), step(hash1(s * 91 + tint), snowy.y * 0.62) * 0.85);  // some carry snow
}
float3 lit(float3 p, float3 n, float3 albedo) {
    float3 sum = float3(0.0050, 0.0072, 0.0125) * light.z * (1 - daySky.w) + float3(0.30, 0.36, 0.48) * light.x;
    sum += daySky.rgb * daySky.w * (0.62 + 0.30 * n.z) + sunTone.rgb * 1.27 * (max(dot(n, sunWay.xyz), 0) + 0.75 * max(-dot(n, sunWay.xyz), 0));
    for (int k = 0; k < 8; k++) {
        float3 l = leafLight[k].xyz - p;
        float d2 = dot(l, l) + 0.10, c = dot(n, l) / sqrt(d2);
        sum += leafTint[k].rgb * (k < 7 ? lamps.x : lamps.z * (1 - daySky.w)) * (max(c, 0) + 0.65 * max(-c, 0)) / d2;  // light also shines through the leaf
    }
    return albedo * sum;
}
float gust(float3 p, float t) { return noiseTex.SampleLevel(Wrap, float2(p.x * 0.018 - t * 0.060, p.y * 0.011 + t * 0.017), 0).r; }

LeafV VSLeaf(uint id : SV_VertexID) {
    Leaf l = leaves[id / 6];
    float2 q = QUAD[id % 6];
    float t = C1.w, g = air.z * (0.25 + 1.6 * gust(l.pivot, t));
    // the limb bends as a whole, then every leaf flutters on its own
    float bend = l.flex * l.flex * g * (0.10 + 0.075 * sin(t * 1.35 + l.phase) + 0.035 * sin(t * 2.9 + l.phase * 2.3));
    float3 arm = l.at - l.pivot, push = float3(-1, 0.25, -0.22) * bend * length(arm);
    float3 at = l.pivot + normalize(arm + push) * length(arm);
    float a = g * (0.55 * sin(t * (4.1 + 3 * l.seed) + l.seed * 40) + 0.35 * sin(t * (7.3 + 2 * l.seed) + l.phase * 5));
    float3 n0 = cross(l.across, l.along), across = l.across * cos(a) + n0 * sin(a), n = cross(across, l.along);
    float3 p = at + (across * q.x * 0.80 + l.along * (q.y * 0.80 + 0.22)) * l.size;
    LeafV o;
    o.pos = mul(viewProj, float4(p, 1));
    o.uv = q * float2(0.5, -0.5) + 0.5;
    o.color = intoFog(lit(at, n, autumn(l.tint, l.seed)), at);
    return o;
}
LeafV VSFalling(uint id : SV_VertexID) {
    float k = id / 6, t = C1.w, s = hash1(k + 5), y = 9 + 40 * hash1(k + 1);
    float life = frac(t * (0.045 + 0.03 * s) + hash1(k + 2)), z = 7.5 - life * 11.5;
    float x = (-0.24 + 0.72 * hash1(k + 3 + floor(t * (0.045 + 0.03 * s) + hash1(k + 2)) * 17)) * (y + 1.5) * 1.385 - life * 5 * air.z + 0.7 * sin(t * 1.1 + k);
    float a = t * (1.2 + 2 * s) + k, b = t * (0.8 + s) + k * 2;
    float3 u = float3(cos(a), sin(a) * sin(b), sin(a) * cos(b)), v = normalize(cross(u, float3(sin(b), cos(a), 0.4)));
    float2 q = QUAD[id % 6];
    float3 c = float3(x, y, z), p = c + (u * q.x + v * q.y) * 0.062;
    LeafV o;
    o.pos = mul(viewProj, float4(p, 1));
    o.uv = q * 0.5 + 0.5;
    o.color = intoFog(lit(c, normalize(cross(u, v)), autumn(fmod(k, 3), s)), c) * smoothstep(0, 0.05, life);
    return o;
}
float4 PSLeaf(LeafV i) : SV_Target {
    clip(leafShape.Sample(Linear, i.uv).r - 0.42);
    return float4(i.color, 1);
}

LeafV VSBlown(uint id : SV_VertexID) {  // leaves chased along the wet street by the gusts
    float k = id / 6, s = hash1(k + 3), y = k % 5 < 3 ? 25.7 + 7.4 * hash1(k + 1) : 23.4 + 11.6 * hash1(k + 1), t = C1.w;
    float path = 62 * hash1(k + 2) - t * (0.10 + 0.9 * s * s) * air.z, x = 31 - frac(path / -62) * 62;
    float g = gust(float3(x, y, 0), t) * air.z, hop = max(0, sin(t * (1.6 + 2 * s) + k * 3)) * smoothstep(0.45, 1.1, g) * (0.05 + 0.75 * s * s);
    x -= smoothstep(0.4, 1.2, g) * 1.6 * sin(t * 0.7 + k);
    float a = k * 2.4 + t * 2.2 * smoothstep(0.35, 1.0, g), tilt = min(1.3, hop * 5) * sin(t * 5 + k);
    float3 u = float3(cos(a), sin(a), 0), n = normalize(float3(-sin(a) * sin(tilt), cos(a) * sin(tilt), cos(tilt))), v = cross(n, u);
    float2 q = QUAD[id % 6];
    float3 c = float3(x, y, -3.4 + 0.045 + (y < 25.6 || y > 33 ? 0.14 : 0) + hop), p = c + (u * q.x + v * q.y) * 0.075;
    LeafV o;
    o.pos = mul(viewProj, float4(p, 1));
    o.uv = q * 0.5 + 0.5;
    o.color = intoFog(lit(c, n, autumn(fmod(k, 3), s)), c);
    return o;
}

// ------------------------------------------------------------------ power lines that swing, and cars that pass
StructuredBuffer<float4> wirePoints : register(t9);
struct Glow { float4 pos : SV_Position; float2 uv : TEXCOORD0; float4 color : COLOR; };
float3 swing(float4 p) { float g = gust(p.xyz, C1.w) * air.z; return p.xyz + float3(0, 1, 0.12) * p.w * (0.20 * g + 0.16 * g * sin(C1.w * 1.15 + p.x * 0.05) + 0.03 * sin(C1.w * 2.7 + p.x)); }
Glow VSWire(uint id : SV_VertexID) {
    float3 a = swing(wirePoints[id / 6 * 2]), b = swing(wirePoints[id / 6 * 2 + 1]);
    float2 q = QUAD[id % 6];
    float3 p = lerp(a, b, q.x * 0.5 + 0.5), across = normalize(cross(b - a, p - C1.xyz));
    Glow o;
    o.pos = mul(viewProj, float4(p + across * q.y * max(0.012, distance(p, C1.xyz) * 0.00036), 1));
    o.uv = q, o.color = float4(intoFog(float3(0.0035, 0.0040, 0.0060) + daySky.rgb * daySky.w * (0.035 + 0.10 * snowy.y) + float3(0.10, 0.12, 0.16) * light.x, p), 1);
    return o;
}

struct CarVertex { float3 at; float kind; float3 normal; float pad; float3 color; float shine; };
StructuredBuffer<CarVertex> carMesh : register(t9);
struct CarV { float4 pos : SV_Position; float3 world : TEXCOORD0; float3 normal : TEXCOORD1; float4 color : COLOR; nointerpolation float kind : TEXCOORD2; };
cbuffer Which : register(b1) { uint which; uint3 unused; };
CarV VSCar(uint id : SV_VertexID) {
    CarVertex v = carMesh[id];
    float4 c = car[which];
    float cs = cos(c.w), sn = sin(c.w);
    CarV o;
    o.world = c.xyz + float3(v.at.x * cs - v.at.y * sn, v.at.x * sn + v.at.y * cs, v.at.z + 0.006 * sin(C1.w * 7 + v.at.x));
    o.normal = float3(v.normal.x * cs - v.normal.y * sn, v.normal.x * sn + v.normal.y * cs, v.normal.z);
    o.color = float4(v.color, v.shine), o.kind = v.kind;
    o.pos = mul(viewProj, float4(o.world, 1));
    return o;
}
float4 PSCar(CarV i) : SV_Target {
    float3 n = normalize(i.normal), look = normalize(C1.xyz - i.world), color = lerp(i.color.rgb, float3(0.74, 0.78, 0.84), smoothstep(0.55, 0.9, n.z) * saturate(snowy.y * 1.3 - 0.2) * (i.kind < 0.5)), c = lit(i.world, n, color) + color * float3(0.010, 0.013, 0.020);
    float3 m = reflect(-look, n);
    for (int k = 0; k < 8; k++) {  // wet paint mirrors the lamps
        float3 l = leafLight[k].xyz - i.world;
        float d2 = dot(l, l) + 0.2;
        c += leafTint[k].rgb * lamps.x * pow(saturate(dot(m, l / sqrt(d2))), 60) * i.color.a * 2.2 / d2;
    }
    c += lerp(float3(0.006, 0.008, 0.013), float3(0.050, 0.036, 0.026), saturate(0.5 - m.z)) * i.color.a * (0.25 + 0.75 * pow(1 - saturate(dot(n, look)), 3));
    c += (daySky.rgb * daySky.w * smoothstep(-0.1, 0.7, m.z) * 0.8 + sunTone.rgb * 5 * pow(saturate(dot(m, sunWay.xyz)), 90)) * i.color.a * (0.06 + 0.94 * pow(1 - saturate(dot(n, look)), 4));
    if (i.kind > 1.5) c = float3(1.0, 0.045, 0.02) * (0.4 + 4.6 * lamps.x);
    else if (i.kind > 0.5) c = float3(1.0, 0.90, 0.74) * (1.2 + 12.8 * lamps.x);
    return float4(intoFog(c, i.world), 1);
}

// ------------------------------------------------------------------ halos, smoke, rain
struct Spot { float3 at; float size; float power; float3 pad; };
StructuredBuffer<Spot> spots : register(t12);
Texture2D haloTex : register(t13);
Glow VSHalo(uint id : SV_VertexID) {
    Spot s = spots[id / 6];
    float2 q = QUAD[id % 6];
    float3 look = normalize(C1.xyz - s.at), r = normalize(cross(float3(0, 0, 1), look)), u = cross(look, r);
    float far = distance(C1.xyz, s.at), size = s.size * (0.8 + far * 0.010) * (0.85 + 0.35 * air.y);
    Glow o;
    o.pos = mul(viewProj, float4(s.at + look * 0.4 + (r * q.x + u * q.y) * size, 1));
    o.uv = q * 0.5 + 0.5;
    float drift = noiseTex.SampleLevel(Wrap, float2(C1.w * 0.021 + s.at.x * 0.11, s.at.y * 0.07), 0).r;
    o.color = float4((s.power > 0 ? float3(1.0, 0.56, 0.25) : float3(1.0, 0.08, 0.03)) * 0.23 * (0.5 + 0.9 * drift) * (0.35 + 0.75 * air.y) * lamps.x, 1);
    return o;
}
float4 PSHalo(Glow i) : SV_Target { return float4(i.color.rgb * haloTex.Sample(Linear, i.uv).r, 0); }

Glow VSBeam(uint id : SV_VertexID) {  // glow of head and tail lights, and their shine on the wet road
    uint k = id / 6, c = k / 4, part = k % 4;
    float2 q = QUAD[id % 6];
    Glow o;
    o.uv = q * 0.5 + 0.5, o.color = 0, o.pos = float4(0, 0, -1, 1);
    float4 at = car[c];
    if (at.w < -50 || lamps.x < 0.02) return o;
    float glow = lamps.x;
    float cs = cos(at.w), sn = sin(at.w), nose = part < 2 ? -2.35 : 2.35;
    float3 p = at.xyz + float3(nose * cs, nose * sn, 0.70), look = normalize(C1.xyz - p), r = normalize(cross(float3(0, 0, 1), look)), u = cross(look, r);
    float3 tint = part < 2 ? float3(1.0, 0.86, 0.62) : float3(1.0, 0.07, 0.03);
    if (part % 2 == 0) o.pos = mul(viewProj, float4(p + look * 0.5 + (r * q.x + u * q.y) * (part < 2 ? 2.4 : 1.3), 1)), o.color = float4(tint * glow * (part < 2 ? 0.55 : 0.30), 1);
    else {  // a long mirrored streak on the asphalt toward us
        float3 g = float3(p.xy + float2(nose * cs, nose * sn) * 0.6, at.z + 0.03);
        o.pos = mul(viewProj, float4(g + float3(q.x * (part < 2 ? 1.9 : 1.2), q.y * 2.6 - 1.4, 0), 1)), o.color = float4(tint * glow * (1 - 0.8 * snowy.y) * (part < 2 ? 0.42 : 0.20), 1);
    }
    return o;
}

Glow VSSmoke(uint id : SV_VertexID) {
    Spot s = spots[id / 6];
    float2 q = QUAD[id % 6];
    float up = q.y * 0.5 + 0.5, lean = up * up * (1.6 + 1.2 * air.z);
    float3 r = float3(1, 0, 0), p = s.at + r * (q.x * (0.5 + up * 1.7) - lean) + float3(0, 0, up * 5.2);
    Glow o;
    o.pos = mul(viewProj, float4(p, 1));
    o.uv = float2(q.x * 0.5 + 0.5, up);
    o.color = float4(float3(0.050, 0.056, 0.075) * (1 - daySky.w) + daySky.rgb * daySky.w * 0.85 + 0.25 * light.x, s.at.x * 0.37 + s.at.y);
    return o;
}
float4 PSSmoke(Glow i) : SV_Target {
    float t = C1.w;
    float2 n = noiseTex.Sample(Wrap, i.uv * float2(0.5, 0.35) + float2(i.color.a, -t * 0.07)).rg;
    float x = (i.uv.x - 0.5) * 2 + (n.x - 0.5) * 1.1 * i.uv.y, body = exp(-x * x * 5);
    float a = body * smoothstep(0.25, 0.75, n.y + 0.25 * (1 - i.uv.y)) * smoothstep(0, 0.10, i.uv.y) * (1 - i.uv.y) * 0.42;
    return float4(i.color.rgb * a, a);
}

Glow VSRain(uint id : SV_VertexID) {
    float k = id / 6;
    float2 q = QUAD[id % 6];
    float y = 2.6 + 58 * pow(hash1(k), 1.7), speed = 8.5 + 2.5 * hash1(k + 9);
    float top = 1.42 + (y + 1.5) * 0.24, height = (y + 1.5) * 0.36, fall = frac(C1.w * speed / height + hash1(k + 4)), turn = floor(C1.w * speed / height + hash1(k + 4));
    float3 dir = normalize(float3(-0.09 - 0.10 * air.z, 0, -1));
    float3 p = float3((-0.26 + 0.78 * hash1(k * 3 + turn * 13)) * (y + 1.5) * 1.385, y, top - fall * height);
    p.x += dir.x * fall * height;
    float ln = 0.17 + 0.016 * y, w = 0.00036 * (1.2 + y * 0.62);
    float3 v = p + dir * q.y * ln + float3(q.x * w, 0, 0), c = float3(0.020, 0.026, 0.040) * (0.6 + light.z) * (1 - daySky.w) + daySky.rgb * daySky.w * 0.42 + float3(0.16, 0.19, 0.25) * light.x;
    for (int n = 0; n < 8; n++) { float3 l = leafLight[n].xyz - p; c += leafTint[n].rgb * lamps.x * 0.034 / (dot(l, l) + 1.2); }
    Glow o;
    o.pos = mul(viewProj, float4(v, 1));
    o.uv = q;
    o.color = float4(c, 1) * step(hash1(k + 21), air.x);
    return o;
}
Glow VSSnow(uint id : SV_VertexID) {  // flakes that tumble and drift, near ones large and soft
    float k = id / 6, t = C1.w;
    float2 q = QUAD[id % 6];
    float y = 2.2 + 46 * pow(hash1(k), 1.6), speed = 0.75 + 0.75 * hash1(k + 9), height = (y + 1.5) * 0.40, top = 1.42 + (y + 1.5) * 0.25;
    float way = t * speed / height + hash1(k + 4), fall = frac(way), turn = floor(way);
    float3 p = float3((-0.28 + 0.84 * hash1(k * 3 + turn * 13)) * (y + 1.5) * 1.385, y, top - fall * height);
    float g = gust(p, t) - 0.45;
    p.x += -fall * height * (0.15 + 0.55 * air.z) - g * 2.2 * air.z + 0.16 * sin(t * (0.9 + hash1(k + 6)) + k * 2.4), p.y += 0.14 * sin(t * (0.7 + hash1(k + 8)) + k);
    float w = (0.0075 + 0.010 * hash1(k + 12)) * (1 + y * 0.045);
    float3 c = float3(0.030, 0.036, 0.052) * (0.6 + light.z) * (1 - daySky.w) + daySky.rgb * daySky.w * 0.95 + sunTone.rgb * 0.4;
    for (int n = 0; n < 8; n++) { float3 l = leafLight[n].xyz - p; c += leafTint[n].rgb * lamps.x * 0.16 / (dot(l, l) + 1.2); }
    Glow o;
    o.pos = mul(viewProj, float4(p + float3(q.x, 0, q.y) * w, 1));
    o.uv = q, o.color = float4(intoFog(c, p), 1) * step(hash1(k + 21), snowy.x);
    return o;
}
float4 PSSnow(Glow i) : SV_Target { float r = dot(i.uv, i.uv), a = smoothstep(1, 0.1, r) * 0.82 * i.color.a; return float4(i.color.rgb * a, a); }
float4 PSRain(Glow i) : SV_Target { float a = (1 - i.uv.y * i.uv.y) * (1 - abs(i.uv.x)) ; return float4(i.color.rgb * a * 0.72, 0.06 * a * i.color.a); }

// ------------------------------------------------------------------ fireflies over the hedges, on quiet nights without rain or snow
float fireflyBlink(float k, float t) {  // each one breathes light in its own rhythm, with a dark pause
    float beat = frac(t / (2.6 + 3.2 * hash1(k + 31)) + hash1(k + 32));
    return smoothstep(0.0, 0.16, beat) * smoothstep(0.62, 0.22, beat) * (0.55 + 0.45 * hash1(k + 33 + floor(t / (2.6 + 3.2 * hash1(k + 31)) + hash1(k + 32)))) ;
}
float3 fireflyWay(float k, float t) {  // slow loops that never repeat
    float a = 0.31 + 0.25 * hash1(k + 41), b = 0.23 + 0.22 * hash1(k + 42), c = 6.28 * hash1(k + 43);
    return float3(sin(t * a + c) + 0.45 * sin(t * a * 2.3 + c * 2), sin(t * b + c * 3) + 0.4 * sin(t * b * 2.7 + c), 0.5 * sin(t * (a + b) + c * 2) + 0.22 * sin(t * a * 3.1 + c));
}
Glow VSFirefly(uint id : SV_VertexID) {
    float k = id / 6, t = C1.w;
    float2 q = QUAD[id % 6];
    float y = 9.5 + 26 * pow(hash1(k), 1.2);
    float3 p = float3((-0.22 + 0.70 * hash1(k + 1)) * (y + 1.5) * 1.385, y, -3.05 + 2.3 * pow(hash1(k + 2), 1.5)) + fireflyWay(k, t) * float3(1.1, 0.8, 0.55);
    float w = 0.17 + 0.0045 * y;
    Glow o;
    o.pos = mul(viewProj, float4(p + (R1.xyz * q.x + U1.xyz * q.y) * w, 1));
    o.uv = q;
    o.color = float4(float3(0.80, 1.0, 0.22) * fireflyBlink(k, t) * (1 - daySky.w) * saturate(1 - air.x * 4) * saturate(1 - snowy.x * 4) * saturate(1 - snowy.y * 3) * saturate(1.7 - air.z), 1);
    return o;
}
float4 PSFirefly(Glow i) : SV_Target {
    float r = dot(i.uv, i.uv);
    return float4(i.color.rgb * (9.0 * exp(-r * 110) + 0.85 * exp(-r * 8) * smoothstep(1, 0.4, r)), 0);
}

// ------------------------------------------------------------------ fog banks that drift between the houses
Texture2D<float> sceneDepth : register(t14);
float4 PSFog(Full i) : SV_Target {
    float3 d = ray(i.uv);
    float dz = sceneDepth.SampleLevel(Point, i.uv, 0);
    float near = 0.1, far = 2000, view = near * far / (far - dz * (far - near));  // distance along the view direction
    static const float4 BANK[9] = {float4(300, 8, 24, 0.62), float4(232, 1, 19, 0.58), float4(186, -3, 15, 0.55), float4(152, -6, 13, 0.50), float4(117, -5, 6.0, 0.40), float4(98, -9, 6.5, 0.46), float4(76, -9, 5.0, 0.36), float4(58, -8, 5.5, 0.34), float4(43, -4.5, 3.6, 0.24)};
    float3 sum = 0;
    float see = 1;
    for (int k = 8; k >= 0; k--) {  // front to back
        float s = (BANK[k].x - C1.y) / max(d.y, 0.001);
        if (s > view) continue;
        float3 p = C1.xyz + d * s;
        float h = (p.z - BANK[k].y) / BANK[k].z;
        if (h > 1 || h < -1) continue;
        float t = C1.w, size = 1 / (18 + BANK[k].x * 0.16);
        float n = noiseTex.SampleLevel(Wrap, float2(p.x * size + t * 0.0060 * (1 + 0.3 * k), p.z * size * 1.9 + k * 0.37 - t * 0.0016), 0).r * 0.65
                + noiseTex.SampleLevel(Wrap, float2(p.x * size * 2.7 - t * 0.0085, p.z * size * 4.2 + k * 0.61), 0).g * 0.35;
        float shape = (h < 0.25 ? 1 : pow(saturate(1 - (h - 0.25) / 0.75), 1.4)) * saturate(n * 1.9 - 0.42 + 0.5 * (air.y - 1));
        float a = saturate(shape * BANK[k].w * 1.45 * air.y * (1 - 0.62 * daySky.w * saturate(1.5 - air.y)));
        float warm = exp(-abs(BANK[k].x - 80) * 0.020) * saturate(1 - h);
        float3 c = lerp(lerp(float3(0.026, 0.036, 0.060), float3(0.115, 0.074, 0.044), warm * 0.85 * lamps.x), daySky.rgb * (0.60 - 0.08 * sunTone.w) + sunTone.rgb * 0.07, daySky.w) * (0.75 + 0.5 * n) + float3(0.20, 0.24, 0.33) * light.x;
        sum += c * a * see, see *= 1 - a;
    }
    return float4(sum, 1 - see);
}

// ------------------------------------------------------------------ drops on the glass, as slopes that bend the view
struct Drop { float2 at; float size; float tall; };
StructuredBuffer<Drop> drops : register(t15);
struct DropV { float4 pos : SV_Position; float2 uv : TEXCOORD0; float size : TEXCOORD1; };
DropV VSDrop(uint id : SV_VertexID) {
    Drop d = drops[id / 6];
    float2 q = QUAD[id % 6], p = d.at + q * float2(d.size, d.size * d.tall);
    DropV o;
    o.pos = float4((p - glassBox.xy) / glassBox.zw * 2 - 1, 0, 1);
    o.uv = q, o.size = d.size;
    return o;
}
float4 PSDrop(DropV i) : SV_Target {
    float2 q = i.uv;
    if (q.y > 0) q.x *= 1 + 0.55 * q.y * q.y;  // narrower at the top
    float r = dot(q, q);
    clip(1 - r);
    float edge = smoothstep(1, 0.72, r);
    return float4(q * edge, edge, 1);
}
float4 PSTrail(DropV i) : SV_Target { float r = dot(i.uv, i.uv); clip(1 - r); return float4(1, 1, 1, 0.9 * (1 - r)); }

float4 PSDry(Full i) : SV_Target { return sway.w; }  // the wiped trails mist over again

// ------------------------------------------------------------------ the finished picture: town through wet glass, room, desk
Texture2D town : register(t0);
Texture2D roomStatic : register(t1); Texture2D roomLamp : register(t2); Texture2D roomLed : register(t3); Texture2D roomCandle : register(t4); Texture2D roomNight : register(t5); Texture2D roomFlash : register(t6);
Texture2D roomDay : register(t7); Texture2D roomSunA : register(t9); Texture2D roomSunB : register(t10); Texture2D roomData : register(t11);
Texture2D<float> roomDepth : register(t12);
Texture2D itemStatic : register(t13); Texture2D itemLamp : register(t14); Texture2D itemLed : register(t15); Texture2D itemCandle : register(t16); Texture2D itemNight : register(t21); Texture2D itemFlash : register(t22);
Texture2D itemDay : register(t23); Texture2D itemSunA : register(t24); Texture2D itemSunB : register(t25); Texture2D itemData : register(t26);
Texture2D<float> itemDepth : register(t27);
Texture2D wet : register(t28);
Texture2D trails : register(t29);
Texture2D pageRight : register(t30); Texture2D pageLeft : register(t31); Texture2D calendarTex : register(t32);
Texture2DArray notesLarge : register(t33); Texture2DArray notesTall : register(t34); Texture2DArray notesWide : register(t35); Texture2DArray notesSmall : register(t36);
Texture2D terminal : register(t37);

// ---- shadows of the loose things: from the lamp, from the sun, and a soft darkness right around them
float edge2(float2 p, float2 half2) { float2 d = abs(p) - half2; return length(max(d, 0)) + min(max(d.x, d.y), 0); }
float3 looseShade(float3 p) {  // x lamp, y sun, z everything else
    float3 lit3 = 1;
    float3 toLamp = lampAt.xyz - p;
    float2 lampWay = toLamp.xy / max(toLamp.z, 0.2), sunSlope = sunWay.xy / max(sunWay.z, 0.12);
    float up = p.z - lampAt.w;
    const bool sunny = daySky.w > 0 && sunTone.g > 0, lit = lamps.z > 0;  // no shadow is worked out for a light that does not shine
    for (int k = 0; k < 12; k++) {
        float2 d = p.xy - thing[k].xy;
        float tall = thingMore[k].x, base = thing[k].z, reach = length(thingBox[k].xy) + tall * 3.2 + 0.05;
        if (dot(d, d) > reach * reach || up > base + tall * 0.55 || thing[k].w < 0.02) continue;
        float2x2 turn = float2x2(thingBox[k].z, thingBox[k].w, -thingBox[k].w, thingBox[k].z);
        float strong = thingMore[k].y * thing[k].w;
        float lampHidden = 0, sunHidden = 0;
        float3 h = max(base + tall * float3(0.12, 0.50, 0.88) - up, 0);
        [branch] if (lit) [unroll] for (int j = 0; j < 3; j++) lampHidden = max(lampHidden, smoothstep(0.5, -0.5, edge2(mul(turn, d + lampWay * h[j]), thingBox[k].xy) / (0.0025 + h[j] * 0.30)));
        [branch] if (sunny) [unroll] for (int n = 0; n < 3; n++) sunHidden = max(sunHidden, smoothstep(0.5, -0.5, edge2(mul(turn, d + sunSlope * h[n]), thingBox[k].xy) / (0.0020 + h[n] * 0.05)));
        float around = exp(-max(edge2(mul(turn, d), thingBox[k].xy), 0) / (0.006 + tall * 0.30)) * exp(-max(base - up, 0) / 0.012);
        lit3 *= 1 - strong * float3(0.80 * lampHidden, 0.94 * sunHidden, 0.46 * around);
    }
    return float3(lit3.x * (0.4 + 0.6 * lit3.z), lit3.y, lit3.z);
}
float plantShift(float2 uv) {  // leaves lean away from the hand
    float3 d = ray(uv);
    float s = 0;
    [unroll] for (int k = 0; k < 3; k++) {
        float3 q = C1.xyz + d * ((plant[k].y - C1.y) / d.y);
        float h = saturate((q.z - plant[k].z) / 0.24), side = abs(q.x - plant[k].x) / plant[k].w;
        s += sway[k] * h * sqrt(h) * smoothstep(1.35, 0.75, side) * smoothstep(1.35, 1.0, (q.z - plant[k].z) / 0.30);
    }
    return s;
}
float inkOf(int slot, float2 uv) {
    float3 n = note[slot].xyz;
    float2 gx = ddx(uv), gy = ddy(uv);
    if (dot(gx, gx) + dot(gy, gy) > 0.02) gx = gy = 0.002;
    float a, b;
    if (slot == 0) a = notesLarge.SampleGrad(Slanted, float3(uv, n.x), gx, gy).r, b = notesLarge.SampleGrad(Slanted, float3(uv, n.y), gx, gy).r;
    else if (slot == 1) a = notesTall.SampleGrad(Slanted, float3(uv, n.x), gx, gy).r, b = notesTall.SampleGrad(Slanted, float3(uv, n.y), gx, gy).r;
    else if (slot < 6) a = notesWide.SampleGrad(Slanted, float3(uv, n.x), gx, gy).r, b = notesWide.SampleGrad(Slanted, float3(uv, n.y), gx, gy).r;
    else a = notesSmall.SampleGrad(Slanted, float3(uv, n.x), gx, gy).r, b = notesSmall.SampleGrad(Slanted, float3(uv, n.y), gx, gy).r;
    return a * saturate(1 - 2 * n.z) + b * saturate(2 * n.z - 1);  // the old ink fades before the new appears
}

float3 throughGlass(float2 uv) {
    float3 d = ray(uv), p = C1.xyz + d * ((glassBox.w > 0 ? clockSize.w : 0) - C1.y) / d.y;
    float2 g = (p.xz - glassBox.xy) / glassBox.zw;
    float4 w = wet.SampleLevel(Linear, float2(g.x, 1 - g.y), 0);
    float wiped = trails.SampleLevel(Linear, float2(g.x, 1 - g.y), 0).r, t = C1.w;
    float2 slope = w.xy;
    float inside = w.z;
    [unroll] for (int k = 0; k < 2; k++) {  // fine spray: tiny drops that come and go
        float cell = k ? 118 : 62;
        float2 s = p.xz * cell, id = floor(s), f = frac(s) - 0.5;
        float a = hash21(id + k * 71), b = hash21(id * 1.7 + 9 + k), life = frac(t * (0.010 + 0.022 * b) + a);
        float r = (0.10 + 0.26 * b * b) * smoothstep(0, 0.08, life) * smoothstep(1, 0.80, life) * step(a, 0.13 + 0.27 * air.x) * (1 - 0.92 * wiped);
        float2 o = (f - (float2(a, frac(b * 7.3)) - 0.5) * 0.5) / max(r, 0.001);
        float e = smoothstep(1, 0.6, dot(o, o)) * step(0.02, r) * (1 - inside);
        slope += o * e, inside = max(inside, e * 0.9);
    }
    float mist = 0.42 * (1 - wiped) * (0.4 + 0.6 * air.x);
    float2 rim = min(g, 1 - g) * float2(1.0, 0.85);
    float breath = snowy.z * (1 - wiped) * saturate(0.16 + 0.95 * exp(-min(rim.x, rim.y) * 9) + 0.35 * smoothstep(0.30, 0, g.y)) * (0.70 + 0.6 * noiseTex.SampleLevel(Wrap, p.xz * 0.9, 0).r);  // cold outside: the glass mists over
    mist += 2.6 * breath;
    float2 bent = uv - slope * float2(0.085, 0.120) * inside;  // a drop shows the street upside down
    float3 c = town.SampleLevel(Linear, bent, inside > 0.05 ? 1.2 : mist).rgb;
    [branch] if (breath > 0.01) c = lerp(c, town.SampleLevel(Linear, bent, 5).rgb * 0.75 + float3(0.020, 0.015, 0.011) * lamps.z + daySky.rgb * daySky.w * 0.10, 0.42 * breath);
    float film0 = (1 - wiped) * (0.05 + 0.13 * saturate(air.x)) * (0.8 + 0.4 * noiseTex.SampleLevel(Wrap, p.xz * 0.7, 0).g);  // rain leaves a thin film that a hand can wipe away
    c = lerp(c, town.SampleLevel(Linear, bent, 4).rgb * 0.85 + float3(0.010, 0.008, 0.007) * lamps.z + daySky.rgb * daySky.w * 0.06, film0);
    c *= 1 - 0.26 * inside * smoothstep(0.35, 1.0, dot(slope, slope));
    c += inside * pow(saturate(dot(normalize(float3(slope, 1.2)), normalize(float3(-0.35, 0.65, 0.7)))), 26) * float3(0.10, 0.075, 0.050);  // glint from the room
    [branch] if (snowy.y > 0.02) {  // a little snow lies against the bottom of the glass
        float n = noiseTex.SampleLevel(Wrap, float2(p.x * 0.55, 0.3), 0).r * 0.7 + noiseTex.SampleLevel(Wrap, float2(p.x * 2.7, 0.7), 0).g * 0.3, h = snowy.y * (0.012 + 0.075 * n) - (p.z - glassBox.y);
        float3 white = float3(0.030, 0.036, 0.052) * (1 - daySky.w) + float3(0.060, 0.040, 0.024) * lamps.z + daySky.rgb * daySky.w * 0.92 + sunTone.rgb * 0.35;
        c = lerp(c, white * (0.80 + 0.35 * saturate(1 - h * 30)), smoothstep(-0.0015, 0.0025, h));
    }
    return c;
}

static const float kDayIn = 4.6, kSunIn = 1.15;  // the eye adapts: indoors daylight counts for more
// The desk with everything (PSRoom), and the same for parts of the screen where no item stands, or where an item hides the room completely.
Deep desk(Full i, uniform bool anyRoom, uniform bool anyItem, uniform bool plants) {
    float zr = 2, zi = 2;
    float2 pr = i.uv, pi = i.uv;
    float4 dr = float4(0, 0, 0, 1), di = 0, dp = 0, dq = 0;
    if (anyRoom) pr = follow(i.uv, roomDepth, zr), dr = roomData.SampleLevel(Linear, pr, 0), dq = roomData.SampleLevel(Point, pr, 0);
    if (anyItem) pi = follow(plants ? i.uv + float2(plantShift(i.uv), 0) : i.uv, itemDepth, zi), di = itemData.SampleLevel(Linear, pi, 0), dp = itemData.SampleLevel(Point, pi, 0);
    float3 wr = worldAt(i.uv, zr), wi = worldAt(i.uv, zi), sr = 1, si = 1;
    [branch] if (di.w < 0.999 && dr.w > 0.5 && wr.z < lampAt.w + 0.02) sr = looseShade(wr);
    [branch] if (di.w > 0.001 && wi.z < lampAt.w + 0.16 && wi.y < 0.56) si = looseShade(wi);
    float3 room = 0, item = 0;  // only what can be seen is calculated
    float3 sky = daySky.rgb * daySky.w * kDayIn, sun = sunTone.rgb * kSunIn;
    [branch] if (di.w < 0.998 && dr.w > 0.002) {
        room = roomStatic.SampleLevel(Linear, pr, 0).rgb * sr.z + roomLamp.SampleLevel(Linear, pr, 0).rgb * lamps.z * sr.x + roomLed.SampleLevel(Linear, pr, 0).rgb * lamps.y * sr.z + roomCandle.SampleLevel(Linear, pr, 0).rgb * light.y;
        [branch] if (light.x > 0) room += roomFlash.SampleLevel(Linear, pr, 0).rgb * light.x;
        [branch] if (daySky.w < 1) room += roomNight.SampleLevel(Linear, pr, 0).rgb * light.z * (1 - daySky.w);
        [branch] if (daySky.w > 0) room += roomDay.SampleLevel(Linear, pr, 0).rgb * sky * sr.z + lerp(roomSunA.SampleLevel(Linear, pr, 0).rgb, roomSunB.SampleLevel(Linear, pr, 0).rgb, sunWay.w) * sun * sr.y;
    }
    [branch] if (di.w > 0.002) {
        float wax = distance(wi, flameAt.xyz) < 0.075 ? lerp(0.12, 1, lamps.w) : 1;  // the candle glows only while it burns
        item = itemStatic.SampleLevel(Linear, pi, 0).rgb * si.z * wax + itemLamp.SampleLevel(Linear, pi, 0).rgb * lamps.z * si.x + itemLed.SampleLevel(Linear, pi, 0).rgb * lamps.y * si.z + itemCandle.SampleLevel(Linear, pi, 0).rgb * light.y;
        [branch] if (light.x > 0) item += itemFlash.SampleLevel(Linear, pi, 0).rgb * light.x;
        [branch] if (daySky.w < 1) item += itemNight.SampleLevel(Linear, pi, 0).rgb * light.z * (1 - daySky.w);
        [branch] if (daySky.w > 0) item += itemDay.SampleLevel(Linear, pi, 0).rgb * sky * si.z + lerp(itemSunA.SampleLevel(Linear, pi, 0).rgb, itemSunB.SampleLevel(Linear, pi, 0).rgb, sunWay.w) * sun * si.y;
    }
    if (abs(dq.z - 0.6) < 0.01) {
        float2 uv = float2(dq.x, 1 - dq.y);
        float2 off = (uv - calendarDay.xy) * float2(1, 1.255);
        float today = smoothstep(calendarDay.z, calendarDay.z * 0.90, length(off));
        float4 page = calendarTex.SampleBias(Slanted, uv, -0.4);
        room *= lerp(page.rgb, lerp(float3(0.60, 0.10, 0.05), float3(1.10, 1.05, 0.95), 1 - page.g), today);
    }
    static const float3 INK = float3(0.055, 0.042, 0.030);
    if (dq.z > 0.29 && dq.z < 0.45) room *= lerp(1, INK, inkOf(int(round((dq.z - 0.30) / 0.02)), float2(dq.x, 1 - dq.y)));
    if (abs(dp.z - 0.65) < 0.01) item *= lerp(1, INK, inkOf(8, float2(dp.x, 1 - dp.y)));
    if (abs(dp.z - 0.8) < 0.01) {  // the laptop: Claude Code at work
        float2 uv = float2(dp.x, 1 - dp.y), gx = ddx(uv), gy = ddy(uv);
        if (dot(gx, gx) + dot(gy, gy) > 0.01) gx = gy = 0.004;
        item = terminal.SampleGrad(Slanted, uv, gx * 0.8, gy * 0.8).rgb * 1.25 + float3(0.006, 0.006, 0.007) + daySky.rgb * daySky.w * 0.03;
    }
    if (dp.z > 0.15 && dp.z < 0.45) {  // the mushaf pages of the day, laid on the curved paper
        float2 uv = float2(dp.x, 1 - dp.y), gx = ddx(uv), gy = ddy(uv);
        if (dot(gx, gx) + dot(gy, gy) > 0.01) gx = gy = 0;
        // paper under a lamp is bright, but the ink must stay clearly readable
        float shade = max(item.r, max(item.g, item.b));
        item *= 0.58 / (1 + 0.42 * shade);
        item *= dp.z < 0.3 ? pageRight.SampleGrad(Slanted, uv, gx, gy).rgb : pageLeft.SampleGrad(Slanted, uv, gx, gy).rgb;
    }
    else {  // the half-covered pixels along the paper's edge get the same treatment, or they would shine white
        float2 px = screen.zw * 1.2;
        float near = 0;
        [branch] if (di.w > 0.002) [unroll] for (int k = 0; k < 4; k++) { float v = itemData.SampleLevel(Point, pi + px * float2(k == 0 ? 1 : k == 1 ? -1 : 0, k == 2 ? 1 : k == 3 ? -1 : 0), 0).z; near = max(near, v > 0.15 && v < 0.45); }
        float shade = max(item.r, max(item.g, item.b));
        if (near > 0 && shade > 0.45) item *= 0.50 / (1 + 0.42 * shade);
    }
    float3 c = 0;
    [branch] if (dr.w < 0.996 && di.w < 0.996) c = throughGlass(i.uv) * (1 - dr.w);
    c = (c + room) * (1 - di.w) + item;
    Deep o;
    o.color = float4(c, 1);
    o.depth = di.w > 0.5 ? deviceDepth(wi) : dr.w > 0.5 ? deviceDepth(wr) : 0.9999;
    return o;
}
Deep PSRoom(Full i) { return desk(i, true, true, true); }
Deep PSRoomStill(Full i) { return desk(i, true, true, false); }  // no plant near that could sway
Deep PSRoomBare(Full i) { return desk(i, true, false, false); }
Deep PSRoomItem(Full i) { return desk(i, false, true, false); }
Deep PSRoomGlass(Full i) { Deep o; o.color = float4(throughGlass(i.uv), 1), o.depth = 0.9999; return o; }  // only the window

// ------------------------------------------------------------------ the loose things and the robot arm, as real 3D pieces with their own saved light
struct LooseVertex { float3 at; float owner; float3 normal; float joint; float2 uv; float2 pad; };
StructuredBuffer<LooseVertex> looseMesh : register(t10);
Texture2D looseColor : register(t0); Texture2D looseGlow : register(t1); Texture2D looseLamp : register(t2); Texture2D looseWarm : register(t3); Texture2D looseDay : register(t4);
Texture2DArray deskLight : register(t5);  // first: lamp, LED and daylight falling on every place of the desk. Then the five suns that reach it
Texture2D<float> behind : register(t6);
struct LooseV { float4 pos : SV_Position; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; nointerpolation float3 share : TEXCOORD3; nointerpolation float2 state : TEXCOORD4; };
float3 fallsOn(float2 p, float layer) { return deskLight.SampleLevel(Linear, float3((p - mapBox.xy) / mapBox.zw, layer), 0).rgb; }
LooseV VSLoose(uint id : SV_VertexID) {
    LooseVertex v = looseMesh[id];
    uint k = uint(v.owner);
    float3 p = v.at, n = v.normal;
    if (v.joint > 0.5) {
        uint b = uint(v.joint) * 3;
        p = float3(dot(bone[b].xyz, p) + bone[b].w, dot(bone[b + 1].xyz, p) + bone[b + 1].w, dot(bone[b + 2].xyz, p) + bone[b + 2].w);
        n = float3(dot(bone[b].xyz, n), dot(bone[b + 1].xyz, n), dot(bone[b + 2].xyz, n));
    }
    p += float3(thing[k].xy - thingHome[k].xy, thing[k].z - thingHome[k].z);
    LooseV o;
    o.pos = mul(viewProj, float4(p, 1));
    o.uv = v.uv, o.world = p, o.normal = n;
    o.share = clamp(fallsOn(thing[k].xy, 0) / max(fallsOn(thingHome[k].xy, 0), 1e-4), 0.25, 3.0);  // how much brighter its new place is
    o.state = float2(thing[k].w, thingMore[k].z);
    if (thing[k].w < 0.004) o.pos = float4(0, 0, -1, 1);
    return o;
}
float4 PSLoose(LooseV i) : SV_Target {
    float2 at = (i.pos.xy + float2(0, lampSuns.z)) * screen.zw;  // the picture of the loose things starts lower on the screen
    float room = behind.SampleLevel(Point, at, 0), nearZ = 0.1, farZ = 2000, seenAt = nearZ * farZ / (farZ - room * (farZ - nearZ)), mine = nearZ * farZ / (farZ - i.pos.z * (farZ - nearZ));
    clip(seenAt + 0.004 - mine);
    float3 color = looseColor.Sample(Linear, i.uv).rgb, n = normalize(i.normal);
    float3 c = looseGlow.Sample(Linear, i.uv).rgb + looseLamp.Sample(Linear, i.uv).rgb * i.share.x * lamps.z + looseWarm.Sample(Linear, i.uv).rgb * i.share.y * lamps.y;
    [branch] if (daySky.w > 0) {
        c += looseDay.Sample(Linear, i.uv).rgb * i.share.z * daySky.rgb * daySky.w * kDayIn;
        float2 q = i.world.xy - sunWay.xy / max(sunWay.z, 0.12) * (i.world.z - lampAt.w);  // where this sunbeam would meet the desk
        float sun = lerp(fallsOn(q, lampSuns.x).r, fallsOn(q, lampSuns.y).r, sunWay.w);
        c += color * sun * sunTone.rgb * kSunIn * saturate(dot(n, sunWay.xyz) * 1.15) / max(sunWay.z, 0.2);
    }
    c += color * float3(0.30, 0.36, 0.48) * 0.25 * light.x;
    c *= 1 + 0.22 * i.state.y;
    return float4(c, 1) * i.state.x;
}
Texture2D looseDone : register(t0);
float4 PSLay(Full i) : SV_Target { return looseDone.SampleLevel(Linear, i.uv, 0); }

// status lights of the PLC: first the four at the buttons, then inputs and outputs
StructuredBuffer<float4> boardSpots : register(t15);
// ------------------------------------------------------------------ live things in the room
static const uint SEG[10] = {63, 6, 91, 79, 102, 109, 125, 7, 127, 111};
Glow VSDigits(uint id : SV_VertexID) {
    uint k = id / 6, digit = k / 7, seg = k % 7;
    float2 q = QUAD[id % 6];
    Glow o;
    o.uv = q, o.color = 0, o.pos = float4(0, 0, -1, 1);
    float h = clockSize.x, w = h * 0.50, t = h * 0.085, step1 = w * 1.55, colon = h * 0.36, total = step1 * 4 + colon - w * 0.55;
    if (k >= 28) {  // the two dots blink once a second
        if (k > 29) return o;
        float2 c = float2(-total / 2 + step1 * 2 + h * 0.07, (k == 28 ? 1 : -1) * h * 0.20) + q * t * 0.55;
        o.pos = mul(viewProj, float4(clockAt.xyz + float3(c.x, 0, c.y), 1));
        o.color = float4(float3(0.78, 0.90, 1.0) * 2.6 * (frac(C1.w * 0.5) < 0.5 ? 1 : 0.12), 1);
        return o;
    }
    uint number = (uint(clockAt.w) / uint(round(pow(10, 3 - digit)))) % 10;
    if (!((SEG[number] >> seg) & 1)) return o;
    static const float3 PLACE[7] = {float3(0, 0.5, 0), float3(0.5, 0.25, 1), float3(0.5, -0.25, 1), float3(0, -0.5, 0), float3(-0.5, -0.25, 1), float3(-0.5, 0.25, 1), float3(0, 0, 0)};
    float3 s = PLACE[seg];
    float2 half2 = s.z > 0.5 ? float2(t / 2, h / 4 - t * 0.12) : float2(w / 2 - t * 0.12, t / 2);
    float2 c = float2(-total / 2 + digit * step1 + (digit > 1 ? colon : 0) + w / 2 + s.x * w, s.y * h) + q * half2;
    o.pos = mul(viewProj, float4(clockAt.xyz + float3(c.x, 0, c.y), 1));
    o.color = float4(float3(0.78, 0.90, 1.0) * 2.6, 1);
    return o;
}
float4 PSPlain(Glow i) : SV_Target { return i.color; }

float curl(float4 at, float2 size, float2 uv) {  // smoke steps aside for the hand, more where it is higher
    float3 look = normalize(C1.xyz - at.xyz), r = normalize(cross(float3(0, 0, 1), look));
    float2 d = float2(dot(at.xyz - hand.xyz, r) + (uv.x - 0.5) * 2 * size.x, at.z + uv.y * 2 * size.y - hand.z);
    return hand.w * exp(-dot(d, d) / 0.0032) * (d.x < 0 ? -1 : 1) * uv.y;
}
Glow sprite(uint id, float4 at, float2 size, float2 anchor) {
    float2 q = QUAD[id % 6];
    float3 look = normalize(C1.xyz - at.xyz), r = normalize(cross(float3(0, 0, 1), look));
    Glow o;
    o.pos = mul(viewProj, float4(at.xyz + look * 0.012 + r * (q.x + anchor.x) * size.x + float3(0, 0, 1) * (q.y + anchor.y) * size.y, 1));
    o.uv = q * 0.5 + 0.5, o.color = 1;
    return o;
}
Glow VSBoard(uint id : SV_VertexID) {
    float4 s = boardSpots[id / 6];
    int n = int(s.w);
    Glow o = sprite(id, float4(s.xyz, 0), 0.0095, 0);
    float3 c = float3(0.10, 1.0, 0.42);
    float on = n == 0 ? 1 : n == 1 ? board.x : n == 2 ? 0 : n == 3 ? board.y : n < 12 ? (int(board.z) >> (n - 4)) & 1 : (int(board.w) >> (n - 12)) & 1;
    if (n == 3) c = float3(1.0, 0.62, 0.12);
    o.color = float4(c * (on * 0.8 + 0.004), 1);
    return o;
}
Glow VSFlame(uint id : SV_VertexID) { return sprite(id, flameAt, float2(0.024, 0.034), float2(0, 0.62)); }
float4 PSFlame(Glow i) : SV_Target {  // a small flame that leans and stretches, blue at the wick
    float t = C1.w, y = i.uv.y, sway = (noiseTex.Sample(Wrap, float2(t * 0.23, 0.3)).r - 0.5) * 0.55 + 0.05 * sin(t * 9);
    float x = (i.uv.x - 0.5) * 2 - sway * y * y * 1.1, h = (y - 0.17) / (0.56 * (0.86 + 0.22 * light.y));
    float w = 0.27 * pow(saturate(h), 0.45) * pow(saturate(1 - h), 0.75) * 1.7, body = smoothstep(w, w * 0.45, abs(x)) * step(0, h) * step(h, 1);
    float core = smoothstep(w * 0.8, 0, abs(x)) * smoothstep(0, 0.3, h) * smoothstep(1, 0.35, h);
    float3 c = lerp(float3(3.4, 1.10, 0.20), float3(7.5, 4.6, 1.9), core) * smoothstep(0.02, 0.35, h) + float3(0.10, 0.22, 0.9) * smoothstep(0.30, 0.02, h);
    float halo = exp(-dot(float2(x, (y - 0.42) * 2.3), float2(x, (y - 0.42) * 2.3)) * 3.2) * 0.10 * light.y;
    return float4(c * body + float3(1.0, 0.48, 0.16) * halo * smoothstep(1, 0.6, abs(i.uv.x - 0.5) * 2) * smoothstep(1, 0.7, abs(y - 0.5) * 2), 0) * saturate(lamps.w);
}
Glow VSPuff(uint id : SV_VertexID) { return sprite(id, float4(flameAt.xyz, 0), float2(0.045, 0.15), float2(0, 1)); }
float4 PSPuff(Glow i) : SV_Target {  // the candle was blown out: one curling breath of smoke
    float t = C1.w, y = i.uv.y, x = (i.uv.x - 0.5) * 2, age = 1 - flameAt.w, n = noiseTex.Sample(Wrap, float2(y * 0.7 - t * 0.12, 0.4)).r - 0.5;
    float c = n * 2.1 * y, w = 0.035 + 0.16 * y, a = exp(-(x - c) * (x - c) / (w * w)) * smoothstep(0, 0.03, y) * smoothstep(1, 0.4, y) * smoothstep(age * 2.6 + 0.05, age * 2.6 - 0.35, y) * smoothstep(0, 0.35, flameAt.w) * 0.85 * smoothstep(1, 0.7, abs(x));
    return float4((float3(0.16, 0.15, 0.15) + daySky.rgb * daySky.w * 0.3) * a, a * 0.35);
}
Glow VSSteam(uint id : SV_VertexID) { return sprite(id, steamAt, float2(0.062, 0.115), float2(0, 1)); }
float4 PSSteam(Glow i) : SV_Target {
    float t = C1.w, y = i.uv.y, x = (i.uv.x - 0.5) * 2 - curl(steamAt, float2(0.062, 0.115), i.uv) * 0.9, a = 0;
    for (int k = 0; k < 3; k++) {
        float n = noiseTex.Sample(Wrap, float2(y * 0.32 - t * 0.052 + k * 0.31, k * 0.27 + t * 0.012)).r - 0.5;
        float c = (k - 1) * 0.13 + n * 1.5 * y, w = 0.075 + 0.20 * y;
        a += exp(-(x - c) * (x - c) / (w * w)) * (0.4 + 1.2 * noiseTex.Sample(Wrap, float2(x * 0.22 + k, y * 0.5 - t * 0.085)).g) * 0.40;
    }
    a *= smoothstep(0, 0.10, y) * pow(1 - y, 1.5) * smoothstep(1, 0.6, abs(x));
    return float4((float3(0.30, 0.215, 0.145) * (0.35 + 0.65 * lamps.z) + daySky.rgb * daySky.w * 0.20) * a * 0.55, a * 0.22);
}
Glow VSIncense(uint id : SV_VertexID) { return sprite(id, incenseAt, float2(0.075, 0.215), float2(0, 1)); }
float4 PSIncense(Glow i) : SV_Target {  // one thin thread that breaks into curls
    float t = C1.w, y = i.uv.y, x = (i.uv.x - 0.5) * 2 - curl(incenseAt, float2(0.075, 0.215), i.uv) * 1.1, a = 0, rise = saturate((y - 0.22) / 0.78);
    for (int k = 0; k < 4; k++) {
        float n = noiseTex.Sample(Wrap, float2(y * 0.55 - t * 0.075, 0.13 + k * 0.021 * (1 + rise * 3))).r - 0.5;
        float m = noiseTex.Sample(Wrap, float2(y * 1.7 - t * 0.15, 0.61 + k * 0.030)).g - 0.5;
        float c = 0.03 * sin(y * 7 - t * 1.4) + rise * (n * 1.7 + m * 0.5), w = 0.012 + 0.080 * rise * rise;
        a += exp(-(x - c) * (x - c) / (w * w)) * 0.010 / w * (0.6 + 0.4 * rise);
    }
    a *= smoothstep(0, 0.02, y) * smoothstep(1, 0.45, y) * smoothstep(1, 0.7, abs(x));
    return float4((float3(0.17, 0.165, 0.175) * (0.35 + 0.65 * lamps.z) + daySky.rgb * daySky.w * 0.25) * a, a * 0.25);
}
Glow VSLed(uint id : SV_VertexID) {
    Glow o = sprite(id, ledAt, float2(0.010, 0.010), 0);
    o.color = float4(float3(0.10, 1.0, 0.30) * (frac(C1.w * 0.8) < 0.55 ? 1 : 0.03), 1);
    return o;
}
float4 PSLed(Glow i) : SV_Target { float r = length(i.uv - 0.5) * 2; return float4(i.color.rgb * (smoothstep(0.30, 0.16, r) * 9 + exp(-r * r * 9) * 0.6 * smoothstep(1, 0.7, r)), 0); }

Glow VSDust(uint id : SV_VertexID) {  // specks floating in the lamp light
    float k = id / 6, t = C1.w;
    float3 p = float3(-0.35 + 1.0 * hash1(k), -0.25 + 0.6 * hash1(k + 1), 0.86 + 0.62 * hash1(k + 2));
    p += 0.055 * float3(sin(t * 0.11 + k), sin(t * 0.083 + k * 2.1), sin(t * 0.071 + k * 3.7)) + float3(0, 0, 0.02 * sin(t * 0.031 + k));
    float glow = exp(-dot((p - float3(0.10, 0.05, 1.12)) * float3(2.2, 2.2, 2.0), (p - float3(0.10, 0.05, 1.12)) * float3(2.2, 2.2, 2.0))) * (0.5 + 0.5 * sin(t * (0.4 + hash1(k + 7)) + k * 9));
    Glow o = sprite(id, float4(p, 0), 0.0011 + 0.0012 * hash1(k + 5), 0);
    o.color = float4((float3(1.0, 0.68, 0.38) * lamps.z + sunTone.rgb * 0.5) * saturate(glow) * 0.55, 1);
    return o;
}
float4 PSDust(Glow i) : SV_Target { float r = length(i.uv - 0.5) * 2; return float4(i.color.rgb * smoothstep(1, 0, r), 0); }

// ------------------------------------------------------------------ glow around lights, film color, canvas
Texture2D picture : register(t0);
Texture2D glowTex : register(t1);
float4 PSBright(Full i) : SV_Target {
    float3 c = 0;
    float2 px = screen.zw;
    [unroll] for (int k = 0; k < 4; k++) c += min(picture.SampleLevel(Linear, i.uv + px * float2(k & 1 ? 1 : -1, k & 2 ? 1 : -1), 0).rgb, 12) * 0.25 * 1.35;
    float l = dot(c, float3(0.2126, 0.7152, 0.0722));
    return float4(c * min(l, 9) / max(l, 1e-5) * smoothstep(0.75, 3.0, l), 1);
}
float4 PSDown(Full i) : SV_Target {
    float2 px;
    picture.GetDimensions(px.x, px.y);
    px = 1 / px;
    float3 c = picture.SampleLevel(Linear, i.uv, 0).rgb * 4;
    [unroll] for (int k = 0; k < 4; k++) c += picture.SampleLevel(Linear, i.uv + px * float2(k & 1 ? 1 : -1, k & 2 ? 1 : -1), 0).rgb;
    return float4(c / 8, 1);
}
float4 PSUp(Full i) : SV_Target {
    float2 px;
    picture.GetDimensions(px.x, px.y);
    px = 0.5 / px;
    float3 c = 0;
    static const float2 O[8] = {float2(-2, 0), float2(-1, 1), float2(0, 2), float2(1, 1), float2(2, 0), float2(1, -1), float2(0, -2), float2(-1, -1)};
    [unroll] for (int k = 0; k < 8; k++) c += picture.SampleLevel(Linear, i.uv + px * O[k], 0).rgb * (k & 1 ? 2 : 1);
    return float4(c / 12, 1);
}
float film(float x) { x = max(0, x); return saturate((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)); }
float4 PSFilm(Full i) : SV_Target {
    float3 c = picture.SampleLevel(Linear, i.uv, 0).rgb * 1.35 + glowTex.SampleLevel(Linear, i.uv, 0).rgb * 0.17;
    float l = dot(c, float3(0.2126, 0.7152, 0.0722)), warm = saturate((c.r - c.b) / (c.r + c.b + 1e-4) * 1.3);
    c = max(0, lerp(l, c, 1.10 + 0.10 * warm));
    float dark = 1 - smoothstep(0, 0.20, l);
    c += lerp(float3(0.0042, 0.0050, 0.0092), float3(0.0085, 0.0046, 0.0024), warm) * dark;
    float2 q = i.uv - 0.5;
    c *= 1 - 0.62 * smoothstep(0.26, 0.98, q.x * q.x * 1.5 + q.y * q.y * 1.7);
    float3 t = float3(film(c.r * 0.92), film(c.g * 0.86), film(c.b * 0.90));
    float2 px = i.uv * float2(1920, 1080);
    float weave = 0.5 * sin(px.x * 2.1 + 0.6 * sin(px.y * 0.7)) * sin(px.y * 2.3);
    float grain = (0.010 * weave + 0.013 * (hash21(floor(px) + floor(C1.w * 12) * 0.37) - 0.5)) * (1 - 0.55 * dot(t, float3(0.2126, 0.7152, 0.0722)));
    return float4(saturate(pow(t, 1 / 2.2) * (1 + grain) + grain * 0.35), 1);
}
