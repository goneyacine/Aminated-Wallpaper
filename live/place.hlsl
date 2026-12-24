// The other worlds: a real place outside, a room in front of it. Compiled together with shaders.hlsl, whose sky, noise and film it shares.
// The view: x right, y forward, z up, in meters from the eye.
cbuffer PlaceFrame : register(b3) {
    float4 lens;        // outside picture: half width, half height, shift up, zoom of the margin
    float4 pitch;       // cosine and sine of looking down, height of the eye above the ground, how clear the air is (meters)
    float4 roomLens;    // room picture: half width, half height, zoom of the margin
    float4 roomPitch;   // cosine and sine, for the room
    float4 step_;       // how far the eye has moved from where the room was rendered: right, forward, up. w: seconds
    float4 dayLight;    // color of the light from the sky, w: 0 night to 1 day
    float4 sunLight;    // color and strength of the sun, w: blend between the two saved suns
    float4 mixes;       // street lamps, room lamp, fire, moonlight
    float4 sky_;        // rain, snow, wind, fog
    float4 more;        // dust, cloud, lightning, dusk
    float4 moonAt;      // direction of the moon in the sky's own frame, w: phase 0 to 1
    float4 crowd;       // how many, the eye on the map: east and north, cosine of the heading
    float4 crowd2;      // sine of the heading, height of the ground below the eye, prayer glow, wet ground
    float4 shadow_;     // where a shadow of a grown person falls: right, forward, how strong it is
    float4 flagAt;      // the flag on the table: left, top, right, bottom of the cloth in the room picture
};
Texture2D farDay : register(t0); Texture2D farSunA : register(t1); Texture2D farSunB : register(t2); Texture2D farNight : register(t3);
Texture2D farInfo : register(t4); Texture2D<float> farDepth : register(t5);
Texture2D nearDay : register(t9); Texture2D nearSunA : register(t10); Texture2D nearSunB : register(t11); Texture2D nearLamp : register(t12); Texture2D nearInfo : register(t14);
Texture2D<float> nearDepth : register(t15); Texture2D nearFire : register(t16);
Texture2D outsideView : register(t17);
Texture2D dayRight : register(t18); Texture2D dayLeft : register(t19);  // the pages of the mushaf for today

float3 farRay(float2 p) { float2 d = float2((p.x * 2 - 1) * lens.x, (1 - 2 * p.y) * lens.y + lens.z); return float3(d.x, pitch.x - d.y * pitch.y, pitch.y + d.y * pitch.x); }  // one meter along the view, turned level
float2 farPlace(float2 uv) { return 0.5 + (uv - 0.5) / lens.w; }

float3 placeSky(float3 d) {
    float3 n = normalize(d);
    float3 c = skyColor(n);
    float night = 1 - dayLight.w, open = saturate(1 - more.y * 1.15) * night * (1 - more.x);
    [branch] if (open > 0.01) {
        float2 g = float2(atan2(n.x, n.y), asin(n.z)) * 95, cell = floor(g);
        float2 in_ = frac(g) - 0.5, at = (hash2(cell.x * 7.3 + cell.y * 113.7) - 0.5) * 0.7;
        float seed = hash21(cell * 1.37), r = length(in_ - at), big = 0.035 + 0.05 * pow(hash21(cell + 9), 6);
        c += step(0.72, seed) * smoothstep(big * 1.6, 0, r) * lerp(float3(0.75, 0.85, 1), float3(1, 0.88, 0.72), hash21(cell + 3)) * (0.10 + 1.5 * pow(hash21(cell + 5), 5)) * (0.75 + 0.25 * sin(step_.w * (1 + 3 * seed) + seed * 40)) * open * smoothstep(0.0, 0.12, n.z);
        // now and then a shooting star, somewhere else every time
        float turn = step_.w / 17, which = floor(turn), age = frac(turn) * 17;
        [branch] if (age < 1.1 && hash1(which + 3) > 0.35) {
            float az = (hash1(which) - 0.5) * 0.85, el = 0.10 + 0.16 * hash1(which + 1), way = hash1(which + 2) * 2 - 1;
            float2 at = float2(atan2(n.x, n.y) - 0.157, asin(n.z)), from = float2(az, el), dir = normalize(float2(way, -0.42 - 0.3 * hash1(which + 5)));
            float2 v = at - from - dir * age * 0.34;
            float along = -dot(v, dir), side_ = abs(dot(v, float2(-dir.y, dir.x)));
            float tail = 0.03 + 0.12 * smoothstep(0, 0.4, age);
            c += float3(1.5, 1.7, 2.1) * smoothstep(0.0011, 0.0002, side_ * (1 + 0.5 * along / tail)) * smoothstep(tail, 0, along) * step(0, along) * smoothstep(0, 0.12, age) * smoothstep(1.1, 0.55, age) * open;
        }
        // the moon with its real phase
        float3 side = normalize(cross(moonAt.xyz, float3(0, 0, 1))), up = cross(side, moonAt.xyz);
        float2 m = float2(dot(n, side), dot(n, up)) / 0.0135;
        float front = step(0, dot(n, moonAt.xyz)), rr = dot(m, m);
        if (rr < 1.3) {
            float z = sqrt(saturate(1 - rr)), a = moonAt.w * 6.28318;
            float light_ = smoothstep(-0.05, 0.05, dot(float3(m.x, m.y, z), float3(sin(a), 0, -cos(a))));
            float spots = 0.80 + 0.35 * noiseTex.SampleLevel(Wrap, m * 0.11 + 0.3, 0).r;
            c = lerp(c, float3(2.6, 2.45, 2.1) * spots * light_ + float3(0.012, 0.016, 0.026), smoothstep(1.06, 0.94, sqrt(rr)) * front * open);
        }
        c += float3(0.10, 0.13, 0.20) * exp(-sqrt(rr) * 0.28) * front * open * (0.2 + 0.8 * saturate(1 - abs(moonAt.w * 2 - 1)));
    }
    return c;
}
float3 airColor(float low) {  // what far things fade into
    float3 day = dayLight.rgb * (0.60 - 0.10 * more.y) + sunLight.rgb * 0.06;
    day = lerp(day, float3(0.92, 0.50, 0.30) * 0.75, more.w * 0.55);
    float3 c = lerp(float3(0.012, 0.018, 0.034) + float3(0.030, 0.020, 0.011) * mixes.x * low, day, dayLight.w);
    c = lerp(c, float3(0.62, 0.42, 0.24) * (0.05 + 0.75 * dayLight.w + 0.10 * mixes.x), saturate(more.x));
    return c + float3(0.20, 0.24, 0.33) * more.z * 0.5;
}

float3 sea(float3 d, float dist, float2 at) {
    float t = step_.w, calm = exp(-dist / 5200);
    // waves of a size that fits the distance, two sizes melting into each other, each turned: no pattern ever repeats in view
    float f = log2(max(dist, 60) / 60), k = floor(f), part = frac(f);
    float2 n = 0;
    [unroll] for (int o = 0; o < 2; o++) {
        float a = (k + o) * 2.4, s = 0.022 * exp2(-(k + o)), c = cos(a), q = sin(a);
        float2 p = float2(at.x * c - at.y * q, at.x * q + at.y * c) * s;
        float2 w = (noiseTex.SampleLevel(Wrap, p + float2(t * 0.011, t * 0.007), 0).rg - 0.5) * 0.6 + (noiseTex.SampleLevel(Wrap, p.yx * 2.63 - float2(t * 0.017, -t * 0.012), 0).rg - 0.5) * 0.4;
        n += w * (o ? part : 1 - part);
    }
    n *= (0.10 + 0.10 * sky_.z) * (0.45 + 0.55 * calm);
    float swell = noiseTex.SampleLevel(Wrap, at * 0.0011 + t * 0.0009, 0).r;
    float3 v = normalize(d), up = normalize(float3(n, 1)), r = reflect(v, up);
    r.z = abs(r.z) + 0.02;
    float shine = 0.03 + 0.97 * pow(1 - saturate(dot(-v, up)), 5);
    float3 deep = float3(0.010, 0.060, 0.085) * dayLight.rgb * dayLight.w * (0.8 + 0.5 * swell) + float3(0.0010, 0.0022, 0.0045);
    float3 c = deep + min(skyColor(normalize(r)), 1.2) * saturate(shine) * (0.55 + 0.35 * swell);
    float glitter = pow(saturate(dot(normalize(r), sunWay.xyz)), 260);
    return c + sunLight.rgb * glitter * 2.2 + float3(0.35, 0.40, 0.55) * pow(saturate(dot(normalize(r), moonAt.xyz)), 180) * mixes.w * (1 - dayLight.w);
}

float haze(float dist, float low) {  // how much of the air one sees instead of the thing behind it
    return 1 - exp(-max(dist - 260 * (1 - saturate(more.x + sky_.w)), 0) / pitch.w * (1 + 5 * sky_.w * (0.4 + low) + 2.2 * sky_.x + 3.0 * sky_.y + 14 * saturate((sky_.y - 1) * 1.8) + 16 * more.x));
}
float4 PSFar(Full i) : SV_Target {
    float2 p = farPlace(i.uv);
    float t = step_.w;
    float3 d = farRay(p);
    float4 info = farInfo.SampleLevel(Linear, p, 0);
    float z = farDepth.SampleLevel(Point, p, 0);
    if (info.x > 0.18 && info.x < 0.32) {  // leaves stir
        float2 n = noiseTex.SampleLevel(Wrap, p * 9 + float2(t * 0.05, t * 0.02), 0).rg - 0.5;
        p += n * float2(0.0028, 0.0012) * sky_.z * saturate(80 / z);
        info = farInfo.SampleLevel(Linear, p, 0);
    }
    if (info.x > 0.34 && info.x < 0.40) {  // the cover of the Kaaba: slow waves run through the heavy cloth
        float2 n = noiseTex.SampleLevel(Wrap, p * float2(26, 7) + float2(-t * 0.055, t * 0.012), 0).rg - 0.5;
        float2 q = p + n * float2(0.00125, 0.00045) * (0.35 + 0.65 * sky_.z);
        if (abs(farInfo.SampleLevel(Point, q, 0).x - 0.37) < 0.03) p = q;
    }
    float cover = info.z, dist = z * length(d);
    float3 c = 0;
    [branch] if (cover > 0.003) {
        float3 open = farDay.SampleLevel(Linear, p, 0).rgb;
        float2 ground = d.xy * z;
        c = farNight.SampleLevel(Linear, p, 0).rgb * mixes.x * (1 + 0.25 * crowd2.z) + open * float3(0.018, 0.025, 0.043) * mixes.w * (1 - dayLight.w);
        [branch] if (dayLight.w > 0) {
            float passing = lerp(1, smoothstep(0.34, 0.60, noiseTex.SampleLevel(Wrap, ground * 0.0016 + float2(t * 0.0032 * sky_.z, t * 0.001), 0).r), saturate(3.2 * more.y * (1 - more.y)));
            c += open * dayLight.rgb * 1.12 * dayLight.w + lerp(farSunA.SampleLevel(Linear, p, 0).rgb, farSunB.SampleLevel(Linear, p, 0).rgb, sunLight.w) * sunLight.rgb * passing;
        }
        c += open * float3(0.62, 0.74, 1.0) * more.z * 0.9;
        float wet = crowd2.w;
        c *= lerp(1, 0.74, wet);
        float flat_ = pow(saturate(info.y), 8);
        [branch] if (wet * flat_ > 0.02) {  // wet stone mirrors the sky and the lamps
            float ripple = noiseTex.SampleLevel(Wrap, ground * 0.21 + t * float2(0.21, -0.17), 0).r;
            float3 v = normalize(d);
            c += cover * wet * flat_ * (0.55 + 0.7 * ripple) * lerp(0.05, 0.55, pow(1 - saturate(-v.z), 4)) * (skyColor(normalize(float3(v.xy, abs(v.z) + 0.05))) * 0.6 + farNight.SampleLevel(Linear, p - float2(0, 0.03), 0).rgb * mixes.x * 0.7);
        }
        if (info.x > 0.42 && info.x < 0.58) c = sea(d, dist, ground) * cover;
        float low = exp(-max(pitch.z + d.z * z, 0) / 90);
        bool kiswa = abs(info.x - 0.37) < 0.03;  // the cover of the Kaaba stays black in clear air
        float f = haze(dist, low);
        if (kiswa) f *= lerp(0.12, 0.7, saturate(more.x + 1.4 * max(sky_.w - 0.72, 0)));  // only real mist, rain and dust veil it
        c = c * (1 - f) + airColor(low) * f * cover;
    }
    if (cover < 0.997) {
        float3 s = placeSky(d);
        float low = 1 - smoothstep(0, 0.16, normalize(d).z), veil = saturate(low * (0.25 * sky_.w + 0.8 * sky_.y + 0.35 * sky_.x) + more.x * 0.88);
        c += lerp(s, airColor(1), veil) * (1 - cover);
    }
    return float4(c, 1);
}

// ---- people, seen from far away: small soft figures. Where they are is worked out in crowd.h
struct Person { float x, y, z, tall, look, umbrella, phase, seen; };
StructuredBuffer<Person> people : register(t20);
struct Walker { float4 pos : SV_Position; float2 uv : TEXCOORD0; nointerpolation float4 cloth : COLOR; float depth : TEXCOORD1; nointerpolation float2 more_ : TEXCOORD2; };
float3 fromEye(float3 p) {  // east, north, up on the map to right, forward, up from the eye. crowd.yz: the eye on the map
    float2 at = p.xy - crowd.yz;
    return float3(at.x * crowd.w - at.y * crowd2.x, at.x * crowd2.x + at.y * crowd.w, p.z - crowd2.y);
}
Walker showWalker(float3 p) {
    float along = p.y * pitch.x + p.z * pitch.y, high = -p.y * pitch.y + p.z * pitch.x;
    float2 s = 0.5 + (float2(0.5 + 0.5 * p.x / along / lens.x, 0.5 - 0.5 * (high / along - lens.z) / lens.y) - 0.5) * lens.w;
    Walker o;
    o.pos = float4(s.x * 2 - 1, 1 - s.y * 2, 0.5, 1), o.depth = along, o.uv = 0, o.cloth = 0, o.more_ = 0;
    return o;
}
static const float2 PQ[6] = {float2(0, 0), float2(1, 0), float2(1, 1), float2(0, 0), float2(1, 1), float2(0, 1)};
float3 clothOf(float look) {  // around the Kaaba most wear white; elsewhere more colors. Women mostly in black
    float n = frac(look * 57.31);
    return look < 0.60 ? float3(0.76, 0.75, 0.72) * (0.82 + 0.28 * n) : look < 0.80 ? float3(0.022, 0.022, 0.026) * (1 + n) : look < 0.90 ? lerp(float3(0.34, 0.29, 0.23), float3(0.20, 0.22, 0.25), n) : lerp(float3(0.10, 0.15, 0.20), float3(0.26, 0.13, 0.10), n);
}
Walker VSShade(uint id : SV_VertexID) {  // the shadow each one throws, and the dark place at their feet
    Person m = people[id / 6];
    float2 q = PQ[id % 6];
    float3 p = fromEye(float3(m.x, m.y, m.z + 0.02));
    float2 away = shadow_.xy * m.tall * (m.umbrella > 0.5 ? 1.25 : 1), side = normalize(float2(-shadow_.y, shadow_.x) + 1e-4) * (m.umbrella > 0.5 ? 0.62 : 0.30);
    p.xy += away * (q.y * 1.06 - 0.06) + side * (q.x * 2 - 1);
    Walker o = showWalker(p);
    o.uv = q, o.cloth = float4(0, 0, 0, m.seen), o.more_ = float2(m.umbrella, 0);
    return o;
}
float4 PSShade(Walker i) : SV_Target {
    float2 p = farPlace(i.pos.xy * screen.zw);
    clip(farDepth.SampleLevel(Point, p, 0) - i.depth + 1.6);
    float x = abs(i.uv.x * 2 - 1), lit_ = saturate(dot(lerp(farSunA.SampleLevel(Linear, p, 0).rgb, farSunB.SampleLevel(Linear, p, 0).rgb, sunLight.w), 1) * 1.6);  // only where the sun reaches the ground
    float a = smoothstep(1, 0.35, x) * lerp(1, 0.55, i.uv.y) * smoothstep(1.0, 0.86, i.uv.y);
    return float4(0, 0, 0, a * (0.20 + shadow_.z * lit_ * 0.62) * i.cloth.a);
}
Walker VSWalker(uint id : SV_VertexID) {
    Person m = people[id / 6];
    float2 q = PQ[id % 6];
    float high = 1.68 * (0.93 + 0.12 * frac(m.look * 91.7)), wide = lerp(1.15, 0.62, saturate(m.tall)), top = high * m.tall;
    float3 p = fromEye(float3(m.x, m.y, m.z));
    float open = m.umbrella > 0.5 ? 1 : 0;
    p.x += (q.x - 0.5) * lerp(wide, 1.25, open) + 0.035 * sin(m.phase * 0.5) * step(0.01, m.phase);
    p.z += q.y * lerp(top, high + 0.42, open) + 0.022 * abs(sin(m.phase)) * step(0.01, m.phase);
    Walker o = showWalker(p);
    o.uv = q, o.cloth = float4(clothOf(m.look), m.seen), o.more_ = float2(open, m.tall);
    if (open > 0.5) o.uv.x = 0.5 + (q.x - 0.5) * 1.25 / wide, o.uv.y = q.y * (high + 0.42) / high;
    return o;
}
float4 PSWalker(Walker i) : SV_Target {
    float2 p = farPlace(i.pos.xy * screen.zw);
    clip(farDepth.SampleLevel(Point, p, 0) - i.depth + 1.6);
    float x = abs(i.uv.x - 0.5) * 2, y = i.uv.y, stand = saturate(i.more_.y);
    float body = lerp(0.74, 0.62, y) * smoothstep(0.90, 0.72, y), head = sqrt(saturate(1 - pow((y - 0.905) / 0.095, 2))) * lerp(0.20, 0.30, stand);
    float soft = 0.16, a = smoothstep(soft, -soft, x - max(body, head)) * step(y, 1);
    float3 color = i.cloth.rgb;
    if (y > 0.85 && dot(color, 1) > 0.9 && frac(dot(color, 917.3)) < 0.62) color = float3(0.085, 0.055, 0.038);  // bare heads, and covered ones
    float round_ = 0.58 + 0.42 * sqrt(saturate(1 - x * x)), up = 0.50 + 0.50 * y;
    if (i.more_.x > 0.5) {  // an umbrella over the head
        float2 v = float2((i.uv.x - 0.5) * 0.62 / 0.58, (y - 0.99) / 0.23);
        float roof = smoothstep(1.08, 0.94, length(v)) * step(0, v.y);
        float pick = frac(dot(color, 371.7));
        color = lerp(color, pick < 0.45 ? float3(0.72, 0.71, 0.68) : pick < 0.7 ? float3(0.03, 0.03, 0.035) : pick < 0.85 ? float3(0.12, 0.22, 0.34) : float3(0.50, 0.42, 0.28), roof), a = max(a, roof), round_ = lerp(round_, 0.70 + 0.40 * v.y, roof), up = lerp(up, 1.05, roof);
    }
    // the same light that falls on the marble next to them
    float3 falls = (farNight.SampleLevel(Linear, p, 0).rgb * mixes.x + farDay.SampleLevel(Linear, p, 0).rgb * (dayLight.rgb * 1.12 * dayLight.w + float3(0.018, 0.025, 0.043) * mixes.w * (1 - dayLight.w))
                 + lerp(farSunA.SampleLevel(Linear, p, 0).rgb, farSunB.SampleLevel(Linear, p, 0).rgb, sunLight.w) * sunLight.rgb) / 0.70;
    float3 c = color * max(falls, 0.02) * round_ * up;
    float f = haze(i.depth * 1.06, 1);
    c = c * (1 - f) + airColor(1) * f;
    a *= i.cloth.a;
    return float4(c * a, a);
}

// ---- rain, snow and dust between the window and the place
float3 fallingStuff(float2 uv, float3 behind) {
    float t = step_.w, wide = uv.x * 1.7778;
    float3 lit_ = dayLight.rgb * dayLight.w * 0.50 + float3(0.030, 0.030, 0.034) * (0.4 + mixes.x) + float3(0.3, 0.36, 0.5) * more.z;
    [branch] if (sky_.x > 0.01) [unroll] for (int k = 0; k < 4; k++) {
        float size = 26 + 26 * k, slant = 0.05 + 0.13 * sky_.z;
        float2 q = float2((wide + uv.y * slant) * size, uv.y);
        float column = floor(q.x), way = q.y * (1.9 + 0.5 * k) - t * (2.6 + 0.9 * hash1(column + k * 91)) + hash1(column * 1.7 + k * 13) * 9;
        float cell = floor(way), on = step(hash21(float2(column, cell) + k * 17.3), sky_.x * 0.55), f = frac(way);
        float line_ = smoothstep(0.5, 0.0, abs(frac(q.x) - 0.5) * (6.5 - k)) * smoothstep(0.0, 0.10, f) * smoothstep(0.42 - 0.05 * k, 0.10, f);
        behind += lit_ * on * line_ * (0.30 - 0.05 * k);
    }
    float blizzard = saturate((sky_.y - 1) * 1.8);
    [branch] if (sky_.y > 0.01) [unroll] for (int j = 0; j < 5; j++) {
        float size = 9 + 8 * j;
        float2 q = float2(wide - t * (0.012 + 0.10 * sky_.z) * (1.4 - 0.16 * j) * (1 + 1.6 * blizzard) + 0.012 * sin(t * 0.7 + uv.y * 9 + j), uv.y - t * (0.095 - 0.011 * j) * (1 + 0.6 * sky_.z)) * size, cell = floor(q);
        float2 at = 0.5 + 0.34 * (hash2(cell.x * 13.7 + cell.y * 71.3 + j * 7) - 0.5) * 2;
        float2 off = frac(q) - at;
        off = lerp(off, float2(dot(off, float2(0.95, -0.31)) * 0.30, dot(off, float2(0.31, 0.95)) * 1.25), blizzard);  // driven flakes become streaks
        float r = length(off), big = 0.055 + 0.05 * hash21(cell + j);
        float a = smoothstep(big, big * 0.25, r) * step(hash21(cell * 1.31 + j), 0.55 * sky_.y) * (0.85 - 0.09 * j);
        behind = lerp(behind, dayLight.rgb * dayLight.w * 0.95 + float3(0.10, 0.11, 0.13) * (0.4 + mixes.x) + lit_ * 0.3, a);
    }
    [branch] if (blizzard > 0.01) {  // white sheets sweep across the valley
        float2 q = float2(wide - t * 0.34, uv.y + 0.22 * wide - t * 0.055);
        float n = noiseTex.SampleLevel(Wrap, q * float2(0.42, 1.15), 0).r * 0.62 + noiseTex.SampleLevel(Wrap, q * float2(1.3, 3.4) - float2(t * 0.21, 0), 0).g * 0.38;
        behind = lerp(behind, dayLight.rgb * dayLight.w * 0.62 + float3(0.050, 0.055, 0.066) * (0.4 + mixes.x), blizzard * (0.16 + 0.62 * smoothstep(0.38, 0.72, n)));
    }
    [branch] if (more.x > 0.01) {
        float2 q = float2(wide - t * 0.16 * sky_.z, uv.y + t * 0.012);
        float n = noiseTex.SampleLevel(Wrap, q * float2(0.55, 1.1), 0).r * 0.6 + noiseTex.SampleLevel(Wrap, q * float2(1.7, 3.6) - float2(t * 0.13, 0), 0).g * 0.4;
        behind = lerp(behind, airColor(1) * (0.8 + 0.5 * n), saturate(more.x * (0.10 + 0.75 * smoothstep(0.35, 0.75, n))));
    }
    return behind;
}
float2 dropsOnGlass(float2 uv) {  // small lenses of water that sit on the pane and slowly change
    float2 bend = 0;
    [unroll] for (int k = 0; k < 2; k++) {
        float2 q = uv * float2(1.7778, 1) * (34 + 30 * k), cell = floor(q);
        float life = step_.w / (16 + 20 * hash21(cell + k)) + hash21(cell + 40), born = floor(life);
        float2 at = 0.5 + 0.60 * (hash2(cell.x * 5.1 + cell.y * 31.7 + born * 3.3 + k) - 0.5);
        float2 v = (frac(q) - at) * float2(1, 0.88);
        float r = 0.09 + 0.17 * hash21(cell + born * 1.9), in_ = saturate(1 - length(v) / r) * step(hash21(cell * 2.3 + born), 0.45 * crowd2.w) * smoothstep(0, 0.04, frac(life)) * smoothstep(1, 0.9, frac(life));
        bend -= v / r * sqrt(in_) * 0.030;
    }
    return bend;
}

Texture2D playerView : register(t38);
float4 PSRoomOpen(Full i) : SV_Target {  // where nothing but the window can be seen
    float2 bend = roomPitch.z > 0 && crowd2.w > 0.02 ? dropsOnGlass(i.uv) : 0;
    return float4(fallingStuff(i.uv, outsideView.SampleLevel(Linear, i.uv + bend, 0).rgb) * (roomPitch.z > 0 ? float3(0.93, 0.95, 0.94) : 1), 1);
}
float4 PSRoomFront(Full i) : SV_Target {
    // where in the saved picture is what we now see at uv? Near things shift more than far ones.
    float2 s = float2((i.uv.x * 2 - 1) * roomLens.x / roomLens.z, (1 - 2 * i.uv.y) * roomLens.y / roomLens.z);
    float2 move = float2(step_.x, step_.z * roomPitch.x - step_.y * roomPitch.y);
    float ahead = step_.y * roomPitch.x + step_.z * roomPitch.y, z = 2;
    float2 p = i.uv;
    [unroll] for (int k = 0; k < 4; k++) {
        float2 v = (s * (z - ahead) + move) / z;
        p = 0.5 + 0.5 * float2(v.x / roomLens.x, -v.y / roomLens.y);
        z = nearDepth.SampleLevel(Linear, p, 0);
    }
    float4 info = nearInfo.SampleLevel(Linear, p, 0);
    if (info.x > 0.18 && info.x < 0.32) p += (noiseTex.SampleLevel(Wrap, p * 5 + step_.w * float2(0.05, 0.03), 0).rg - 0.5) * 0.0036 * sky_.z * roomPitch.w, info = nearInfo.SampleLevel(Linear, p, 0);
    float cover = info.z;
    float3 folds = 1;
    [branch] if (flagAt.z > 0 && p.x > flagAt.x && p.x < flagAt.z + 0.01 && p.y > flagAt.y - 0.03 && p.y < flagAt.w + 0.03) {  // the cloth waves, more toward its free end. The pole stands still
        float u = saturate((p.x - flagAt.x) / (flagAt.z - flagAt.x)), wind = 0.42 + 0.58 * saturate(sky_.z * 0.8), free_ = pow(u, 0.8) * wind;
        float a = u * 7.0 - step_.w * (1.9 + 1.1 * wind), b = u * 11.5 - step_.w * 3.1 + p.y * 40 + 1.3;
        float2 q = p + float2((1 - cos(a)) * 0.0012 * u, sin(a) * 0.0088 + sin(b) * 0.0026 - 0.0060 * u) * float2(1, free_);
        float4 there = nearInfo.SampleLevel(Linear, q, 0);
        if (there.x > 0.015 && there.x < 0.18) p = q, info = there, cover = there.z, folds = (1 + free_ * (0.30 * cos(a) + 0.12 * cos(b))) * float3(1.16, 1.27, 1.44);  // thin white cloth, brighter than the paper beside it
        else if (info.x > 0.015 && info.x < 0.18) cover = 0, folds = 0;  // here one now looks past the cloth, out of the window
    }
    float3 c = 0;
    [branch] if (cover < 0.997) {
        float2 bend = roomPitch.z > 0 && crowd2.w > 0.02 ? dropsOnGlass(i.uv) : 0;
        float3 o = outsideView.SampleLevel(Linear, i.uv + bend, 0).rgb;
        c = fallingStuff(i.uv, o) * (roomPitch.z > 0 ? float3(0.93, 0.95, 0.94) : 1) * (1 - cover);
    }
    float3 seen = c, open = nearDay.SampleLevel(Linear, p, 0).rgb;
    float3 back = sunLight.rgb * (0.42 * (1 - 0.5 * more.y));  // light that the bright city throws back into the room
    c += open * (dayLight.rgb * 1.12 * dayLight.w + back * dayLight.w + float3(0.024, 0.030, 0.050) * mixes.w * (1 - dayLight.w) + float3(0.070, 0.050, 0.030) * mixes.x + float3(0.62, 0.74, 1.0) * more.z * 0.7);
    [branch] if (dayLight.w > 0) c += lerp(nearSunA.SampleLevel(Linear, p, 0).rgb, nearSunB.SampleLevel(Linear, p, 0).rgb, sunLight.w) * sunLight.rgb;
    c += nearLamp.SampleLevel(Linear, p, 0).rgb * mixes.y;
    [branch] if (mixes.z > 0) c += nearFire.SampleLevel(Linear, p, 0).rgb * mixes.z;
    c = seen + (c - seen) * folds;
    float4 page = nearInfo.SampleLevel(Point, p, 0);
    [branch] if (page.x > 0.35 && page.x < 0.65) {  // the pages of the day, laid on the curved paper. Bright paper, but the ink stays readable
        float2 uv = float2(page.y, 1 - page.w), gx = ddx(uv), gy = ddy(uv);
        if (dot(gx, gx) + dot(gy, gy) > 0.01) gx = gy = 0;
        c *= 0.74 / (1 + 0.42 * max(c.r, max(c.g, c.b)));
        c *= page.x < 0.5 ? dayRight.SampleGrad(Slanted, uv, gx, gy).rgb : dayLeft.SampleGrad(Slanted, uv, gx, gy).rgb;
    }
    [branch] if (page.x > 0.68 && page.x < 0.72 || page.x > 0.775 && page.x < 0.805) {  // screens: the radio or television, and the laptop in the lab
        float2 uv = float2(page.y, 1 - page.w), gx = ddx(uv), gy = ddy(uv);
        if (dot(gx, gx) + dot(gy, gy) > 0.01) gx = gy = 0;
        float3 picture = page.x < 0.75 ? playerView.SampleGrad(Slanted, uv, gx, gy).rgb : terminal.SampleGrad(Slanted, uv, gx, gy).rgb;
        c = c * 0.5 + picture * (0.56 + 0.70 * dayLight.w);
    }
    [branch] if (page.x > 0.82) {  // the verse and the two cards that stand on the table: only ink is added to the paper
        int slot = page.x < 0.885 ? 0 : page.x < 0.96 ? 2 : 6;
        c *= 0.86 / (1 + 0.30 * max(c.r, max(c.g, c.b)));
        c *= lerp(1, float3(0.060, 0.043, 0.032), inkOf(slot, float2(page.y, 1 - page.w)));
    }
    return float4(c, 1);
}

float4 PSDark(Full i) : SV_Target { return 0; }

// ------------------------------------------------------------------ the desk in another style, drawn over the finished picture
Texture2D finished : register(t0);
Texture2D<float> finishedDepth : register(t1);
Texture2D drawing : register(t2);  // lettering and measures of the blueprint
static const float BAYER[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};
float4 PSPixels(Full i) : SV_Target {  // a game from the nineties: 384 x 216 fat pixels, few colors, woven shades
    // The notes and verses on the wall keep finer pixels: they must stay readable.
    bool text = i.uv.x > 0.1091 && i.uv.x < 0.3304 && i.uv.y > 0.0271 && i.uv.y < 0.5350;
    float2 size = text ? float2(1152, 648) : float2(384, 216), cell = floor(i.uv * size), at = (cell + 0.5) / size;
    float3 c = 0, most = 0;
    [unroll] for (int k = 0; k < 9; k++) { float3 s = finished.SampleLevel(Linear, at + (float2(k % 3, k / 3) - 1) * 0.30 / size, 0).rgb; c += s; most = max(most, s); }
    c = lerp(c / 9, most, 0.22);
    float l = dot(c, float3(0.30, 0.59, 0.11));
    // things keep a dark outline where the depth jumps
    float2 e = 1 / size;
    float d0 = finishedDepth.SampleLevel(Point, at, 0), z0 = 0.2 / max(1.0001 - d0, 1e-5), jump = 0;
    [unroll] for (int n = 0; n < 4; n++) { float2 o = float2(n == 0 ? 1 : n == 1 ? -1 : 0, n == 2 ? 1 : n == 3 ? -1 : 0) * e; float z = 0.2 / max(1.0001 - finishedDepth.SampleLevel(Point, at + o, 0), 1e-5); jump = max(jump, (z0 - z) / z0); }
    c = lerp(l, c, 1.38);
    c = saturate((c - 0.5) * 1.12 + 0.52) * (z0 < 60 ? 1 - 0.38 * smoothstep(0.05, 0.16, jump) : 1);
    float weave = (BAYER[int(cell.x) % 4 + 4 * (int(cell.y) % 4)] + 0.5) / 16 - 0.5;
    float3 steps = float3(9, 10, 8);
    c = floor(saturate(c) * steps + 0.5 + weave * 0.85) / steps;
    return float4(saturate(c), 1);
}
float paperLine(float2 px, float step_, float wide) { float2 g = abs(frac(px / step_ + 0.5) - 0.5) * step_; return smoothstep(wide, 0, min(g.x, g.y)); }
float4 PSBlueprint(Full i) : SV_Target {  // white lines on blue paper, amber where light burns
    float2 e = screen.zw * 1.15, px = i.uv * float2(1920, 1080);
    float z[9], v[9];
    [unroll] for (int k = 0; k < 9; k++) {
        float2 at = i.uv + (float2(k % 3, k / 3) - 1) * e;
        z[k] = log2(0.2 / max(1.0001 - finishedDepth.SampleLevel(Point, at, 0), 1e-5));
        v[k] = pow(dot(finished.SampleLevel(Linear, at, 0).rgb, float3(0.30, 0.59, 0.11)) + 0.004, 0.55);
    }
    float bend = abs(z[3] + z[5] - 2 * z[4]) + abs(z[1] + z[7] - 2 * z[4]) + 0.5 * (abs(z[0] + z[8] - 2 * z[4]) + abs(z[2] + z[6] - 2 * z[4]));
    float gx = v[2] + 2 * v[5] + v[8] - v[0] - 2 * v[3] - v[6], gy = v[6] + 2 * v[7] + v[8] - v[0] - 2 * v[1] - v[2];
    float mid = (v[0] + v[1] + v[2] + v[3] + v[4] + v[5] + v[6] + v[7] + v[8]) / 9;
    float away = smoothstep(1.4, 2.2, z[4]);  // the town behind the window is drawn lighter
    float shapeLine = smoothstep(0.012, 0.055, bend) * (1 - 0.6 * away), drawn = smoothstep(0.16 + 0.24 * away, 0.62 + 0.55 * away, length(float2(gx, gy)) / (mid + 0.10));
    float3 c = finished.SampleLevel(Linear, i.uv, 0).rgb;
    float warm = saturate((c.r - c.b) * 1.9 - 0.12) * smoothstep(0.42, 0.85, c.r), day = daySky.w;
    float3 paper = lerp(float3(0.030, 0.085, 0.205), float3(0.070, 0.225, 0.450), 0.25 + 0.75 * day);
    paper *= 0.92 + 0.14 * noiseTex.SampleLevel(Wrap, i.uv * float2(3.1, 1.75), 0).r + 0.05 * (hash21(floor(px)) - 0.5);
    float2 q = i.uv - 0.5;
    paper *= 1 - 0.45 * dot(q, q);
    float3 white = float3(0.80, 0.91, 1.0), amber = float3(1.0, 0.76, 0.40);
    float3 ink = lerp(white, amber, warm);
    float3 o = paper + white * (0.030 * paperLine(px, 24, 0.9) + 0.055 * paperLine(px, 120, 1.1));
    o += (white * 0.07 + amber * warm * 0.30) * mid * mid;  // soft shading, as with a pencil
    o = lerp(o, ink, saturate(shapeLine * 0.85 + drawn * 0.55));
    float4 letter = drawing.SampleLevel(Linear, i.uv, 0);
    o = lerp(o, paper, letter.b * 0.93);
    o = lerp(o, lerp(white, amber, letter.g), letter.r * 0.92);
    return float4(saturate(o), 1);
}

// ------------------------------------------------------------------ a fire of logs: tongues that rise, split and vanish, and sparks
cbuffer Fire : register(b4) { float4 fireAt; };  // center of its foot on the screen, half width, height
Glow VSFire(uint id : SV_VertexID) {
    static const float2 Q[6] = {float2(0, 0), float2(1, 0), float2(1, 1), float2(0, 0), float2(1, 1), float2(0, 1)};
    float2 q = Q[id % 6];
    float2 s = float2(fireAt.x + (q.x * 2 - 1) * fireAt.z * 1.9, fireAt.y + fireAt.w * 0.12 - q.y * fireAt.w * 1.75);
    Glow o;
    o.pos = float4(s.x * 2 - 1, 1 - s.y * 2, 0.5, 1), o.uv = float2((q.x * 2 - 1) * 1.9, q.y * 1.75 - 0.12), o.color = 0;
    return o;
}
float4 PSFire(Glow i) : SV_Target {
    float t = step_.w, x = i.uv.x, y = i.uv.y, wind = (sky_.z - 0.5) * 0.35 * roomPitch.w;
    x -= wind * y * y;
    float3 sum = 0;
    [unroll] for (int k = 0; k < 5; k++) {  // five tongues, each with its own place, height and rhythm
        float s = k * 1.7, home = (k - 2) * 0.36 + 0.07 * sin(t * (0.8 + 0.2 * k) + s), reach = (1.22 - 0.24 * abs(k - 2)) * (0.80 + 0.24 * sin(t * (2.1 + 0.5 * k) + s * 2.3) * sin(t * 0.9 + s));
        float h = saturate(y / max(reach, 0.2));
        float n = noiseTex.SampleLevel(Wrap, float2(x * 0.42 + s * 0.37, y * 0.34 - t * (0.40 + 0.06 * k)), 0).r - 0.5, m = noiseTex.SampleLevel(Wrap, float2(x * 1.25 + s, y * 0.85 - t * (0.88 + 0.1 * k)), 0).g - 0.5;
        float mid_ = home * (1 - 0.72 * h) + (n * 1.5 + m * 0.55) * h, wide = 0.30 * pow(1 - h, 0.75) * (0.75 + 0.9 * pow(h, 0.35)) + 0.02;
        float body = smoothstep(wide, wide * 0.25, abs(x - mid_) + m * 0.16) * smoothstep(-0.10, 0.06, y) * step(y, reach) * smoothstep(1.0, 0.72, h);
        float hot = saturate(1.15 - 1.25 * h) * smoothstep(wide * 0.9, 0, abs(x - mid_));
        sum += lerp(float3(0.95, 0.17, 0.018), float3(2.0, 0.92, 0.20), hot) * body * (0.50 + 0.35 * hot);
    }
    sum += float3(0.75, 0.19, 0.03) * exp(-(x * x * 1.5 + (y - 0.35) * (y - 0.35) * 2.6) * 1.7) * 0.22;  // its glow in the air
    float2 g = float2(x * 5.5, y * 3.2 - t * 1.25), cell = floor(g), at = hash2(cell.x * 7.7 + cell.y * 31.1);  // sparks
    float r = length((frac(g) - at) * float2(0.18, 0.31));
    sum += float3(3.2, 1.25, 0.28) * smoothstep(0.018, 0.004, r) * step(0.86, hash21(cell)) * smoothstep(1.6, 0.5, y) * smoothstep(0.05, 0.3, y);
    float edge = smoothstep(1.85, 1.3, abs(i.uv.x)) * smoothstep(1.6, 1.2, i.uv.y);
    return float4(sum * edge * (0.85 + 0.15 * mixes.z) * (1 - 0.45 * crowd2.w * roomPitch.w), 0);
}
float4 PSVapor(Glow i) : SV_Target {  // steam over a warm cup: soft threads that turn and thin out. Same frame as the fire
    float t = step_.w, y = saturate(i.uv.y / 1.55), a = 0;
    for (int k = 0; k < 3; k++) {
        float n = noiseTex.SampleLevel(Wrap, float2(y * 0.32 - t * 0.050 + k * 0.31, k * 0.27 + t * 0.011), 0).r - 0.5, c = (k - 1) * 0.26 + n * 2.3 * y + (sky_.z - 0.5) * 0.7 * roomPitch.w * y * y, w = 0.16 + 0.42 * y;
        a += exp(-(i.uv.x - c) * (i.uv.x - c) / (w * w)) * (0.4 + 1.2 * noiseTex.SampleLevel(Wrap, float2(i.uv.x * 0.22 + k, y * 0.5 - t * 0.080), 0).g) * 0.36;
    }
    a *= smoothstep(0, 0.10, y) * pow(1 - y, 1.5) * smoothstep(1.85, 1.1, abs(i.uv.x));
    return float4((float3(0.30, 0.235, 0.175) * mixes.y * 1.2 + dayLight.rgb * dayLight.w * 0.34 + 0.02) * a * 0.6, a * 0.26);
}

// ------------------------------------------------------------------ small living things and drifting specks
cbuffer Swarm : register(b5) {
    float4 swarm;     // kind, strength, nearest, farthest (meters)
    float4 swarm2;    // lowest, highest (from the eye), size, tone from dark to white
    float4 swarm3;    // a lamp of the room, from the eye: right, forward, up. w: its reach
};
struct Mote { float4 pos : SV_Position; float2 uv : TEXCOORD0; float4 color : COLOR; float depth : TEXCOORD1; nointerpolation float2 life : TEXCOORD2; };
static const float2 MQ[6] = {float2(-1, -1), float2(1, -1), float2(1, 1), float2(-1, -1), float2(1, 1), float2(-1, 1)};
Mote onFar(float3 p, float2 q, float2 size) {  // outside: right, forward, up from the eye
    float along = p.y * pitch.x + p.z * pitch.y, high = -p.y * pitch.y + p.z * pitch.x;
    float2 s = float2(0.5 + 0.5 * (p.x + q.x * size.x) / along / lens.x, 0.5 - 0.5 * ((high + q.y * size.y) / along - lens.z) / lens.y);
    s = 0.5 + (s - 0.5) * lens.w;
    Mote o;
    o.pos = along > 0.5 ? float4(s.x * 2 - 1, 1 - s.y * 2, 0.5, 1) : float4(9, 9, 9, 1), o.uv = q, o.color = 0, o.depth = along, o.life = 0;
    return o;
}
Mote onNear(float3 p, float2 a, float2 b, float2 q) {  // in the room
    float along = p.y * roomPitch.x + p.z * roomPitch.y, high = -p.y * roomPitch.y + p.z * roomPitch.x;
    float2 v = float2(p.x, high) + a * q.x + b * q.y, w = float2(roomLens.x, roomLens.y) / roomLens.z;
    float2 s = float2(0.5 + 0.5 * v.x / along / w.x, 0.5 - 0.5 * v.y / along / w.y);
    Mote o;
    o.pos = along > 0.15 ? float4(s.x * 2 - 1, 1 - s.y * 2, 0.5, 1) : float4(9, 9, 9, 1), o.uv = q, o.color = 0, o.depth = along, o.life = 0;
    return o;
}
Mote VSMote(uint id : SV_VertexID) {
    float k = id / 6, t = step_.w, night = 1 - dayLight.w;
    float2 q = MQ[id % 6];
    int kind = int(swarm.x + 0.5);
    float d = swarm.z + (swarm.w - swarm.z) * pow(hash1(k), 1.4), up = lerp(swarm2.x, swarm2.y, hash1(k + 2));
    if (kind == 0) {  // fireflies
        float3 p = float3((hash1(k + 1) - 0.5) * 2 * d * lens.x, d, up) + fireflyWay(k, t) * float3(1, 0.7, 0.5) * (0.35 + 0.035 * d);
        Mote o = onFar(p, q, swarm2.z * (1.35 + 0.040 * d));
        o.color = float4(float3(0.80, 1.0, 0.22) * fireflyBlink(k, t) * swarm.y, 0), o.life.x = 0;
        return o;
    }
    if (kind == 1) {  // birds: a loose flock on wide circles, each a little apart
        float g = floor(k / 9), r = (0.30 + 0.5 * hash1(g + 5)) * (swarm.w - swarm.z) * 0.5, speed = 9.5 / r * (hash1(g + 6) < 0.5 ? 1 : -1);
        float a = 6.28 * hash1(g + 7) + t * speed + 0.10 * sin(t * 0.13 + g) + (hash1(k + 8) - 0.5) * 0.5;
        float mid_ = (swarm.z + swarm.w) * 0.5, wide = r * (1 + 0.25 * (hash1(k + 9) - 0.5));
        float3 p = float3((hash1(g + 3) - 0.5) * mid_ * lens.x * 0.9 + wide * cos(a), mid_ + wide * 0.75 * sin(a), lerp(swarm2.x, swarm2.y, hash1(g + 4)) + (hash1(k + 2) - 0.5) * r * 0.22 + 0.02 * r * sin(t * 0.7 + k));
        float bank = 0.38 * sign(speed) * sin(a) + 0.12 * sin(t * 0.9 + k * 2), cb = cos(bank), sb = sin(bank);
        Mote o = onFar(p, float2(q.x * cb - q.y * sb, q.x * sb + q.y * cb), swarm2.z * 0.5);
        o.uv = q;
        float glide = smoothstep(0.15, 0.55, sin(t * (0.32 + 0.2 * hash1(k + 11)) + k * 1.9));  // beats, then sails
        o.life = float2(sin(t * (9 + 4 * hash1(k + 10)) + k * 2.7) * (1 - glide) + 0.22 * glide, 0.45 + 0.55 * abs(sin(a)));  // wing beat, and how broadly it is seen
        float3 light_ = dayLight.rgb * dayLight.w * 0.85 + sunLight.rgb * 0.30 + mixes.x * float3(0.17, 0.15, 0.12) * (0.4 + 0.6 * swarm2.w) + mixes.w * night * float3(0.02, 0.025, 0.035);
        o.color = float4(light_ * lerp(0.05, 0.80, swarm2.w) * (0.8 + 0.4 * hash1(k + 12)), swarm.y);
        return o;
    }
    if (kind == 2) {  // petals that let go and sail down across the terrace
        float period = 9 + 7 * hash1(k + 5), age = t / period + hash1(k + 6), n = floor(age), f = frac(age), h = hash1(k * 3 + n);
        float3 p = float3(lerp(-0.4, 2.2, hash1(k * 5 + n + 1)) - f * (0.5 + 1.5 * sky_.z), 1.25 + 1.30 * hash1(k * 7 + n), 1.30 - f * 2.35);
        p.xy += float2(0.16 * sin(t * 1.5 + k * 2) + 0.07 * sin(t * 2.9 + k), 0.08 * sin(t * 1.1 + k * 3)) * smoothstep(0, 0.1, f);
        float a = t * (1.1 + 1.6 * h) + k, b = t * (0.8 + 1.1 * hash1(k + 4)) + k * 2, size = swarm2.z * (0.75 + 0.5 * h);
        Mote o = onNear(p - step_.xyz, float2(cos(a), sin(a) * 0.7) * size, float2(-sin(a) * cos(b), cos(a) * cos(b)) * size * 0.8, q);
        float3 pink = lerp(float3(0.62, 0.045, 0.25), float3(0.72, 0.15, 0.40), hash1(k + 13));
        o.color = float4(pink * (dayLight.rgb * dayLight.w * 0.9 + sunLight.rgb * (0.12 + 0.20 * abs(sin(b))) + mixes.y * float3(0.16, 0.11, 0.07) + night * 0.012), smoothstep(0, 0.04, f) * smoothstep(1, 0.93, f) * swarm.y);
        return o;
    }
    if (kind == 3) {  // dust that floats through the lamp light
        float3 p = float3(-0.95 + 1.9 * hash1(k + 1), 1.05 + 0.85 * hash1(k + 3), -0.56 + 0.85 * hash1(k + 2)) + fireflyWay(k, t * 0.32) * float3(0.05, 0.04, 0.05);
        float3 v = p - swarm3.xyz;
        float near = 1 / (1 + dot(v, v) / (swarm3.w * swarm3.w) * 6);
        Mote o = onNear(p - step_.xyz, float2(swarm2.z, 0), float2(0, swarm2.z), q);
        o.color = float4((float3(1.0, 0.70, 0.42) * mixes.y * (0.06 + near) * 0.5 + sunLight.rgb * 0.10) * (0.25 + 0.75 * pow(0.5 + 0.5 * sin(t * (0.5 + hash1(k + 7)) + k * 9), 3)) * swarm.y, 0), o.life.x = 1;
        return o;
    }
    if (kind == 4) {  // needles of ice that flash in the cold air
        float3 p = float3((hash1(k + 1) - 0.5) * 2 * d * lens.x, d, up) + fireflyWay(k, t * 0.5) * 0.3;
        p.z -= frac(t * 0.02 + hash1(k + 4)) * 1.2;
        Mote o = onFar(p, q, swarm2.z * (0.6 + 0.05 * d));
        o.color = float4(lerp(float3(0.75, 0.88, 1.0), float3(1.0, 0.92, 0.80), hash1(k + 5)) * pow(saturate(sin(t * (0.9 + 1.7 * hash1(k + 6)) + k * 5.1)), 24) * (0.22 * night + 1.6 * dayLight.w) * swarm.y, 0), o.life.x = 1;
        return o;
    }
    // moths that cannot leave the light
    float s = 1.6 + 1.5 * hash1(k + 4), a = t * s + k * 2.1, reach = swarm3.w * (0.35 + 0.65 * hash1(k + 5)) * (0.75 + 0.35 * sin(t * 0.9 + k * 3));
    float3 p = swarm3.xyz + reach * float3(cos(a) + 0.3 * sin(a * 2.7), 0.7 * sin(a * 0.9 + k), 0.75 * sin(a * 1.3 + k * 1.7)) + 0.015 * float3(sin(t * 17 + k), 0, cos(t * 19 + k));
    float beat = 0.35 + 0.65 * abs(sin(t * 23 + k * 5));
    Mote o = onNear(p - step_.xyz, float2(swarm2.z * beat, 0), float2(0, swarm2.z * 0.7), q);
    o.color = float4(float3(0.75, 0.60, 0.42) * mixes.y * (0.35 + 0.65 * night), 0.9 * mixes.y * swarm.y), o.life.x = 2;
    return o;
}
float seenFar(float4 pos, float depth) { return step(depth, farDepth.SampleLevel(Point, farPlace(pos.xy * screen.zw), 0) + 1); }
float seenNear(float4 pos, float depth) { float2 p = 0.5 + (pos.xy * screen.zw - 0.5) / roomLens.z; return 1 - nearInfo.SampleLevel(Linear, p, 0).z * step(nearDepth.SampleLevel(Linear, p, 0), depth); }
float4 PSMoteFar(Mote i) : SV_Target { float r = dot(i.uv, i.uv); return float4(i.color.rgb * (i.life.x < 0.5 ? 9.0 * exp(-r * 110) + 0.85 * exp(-r * 8) * smoothstep(1, 0.4, r) : 6 * exp(-r * 26)) * seenFar(i.pos, i.depth), 0); }
float4 PSBird(Mote i) : SV_Target {
    float x = i.uv.x / i.life.y, ax = abs(x), y = i.uv.y;
    float wing = i.life.x * (0.75 * ax - 0.35 * ax * ax) + 0.10 * ax * (1 - ax), thick = 0.115 * sqrt(saturate(1 - ax)) * (1 - 0.35 * ax);
    float a = smoothstep(thick + 0.045, thick - 0.01, abs(y - wing)) * step(ax, 1);
    float body = smoothstep(1.15, 0.85, length(float2(i.uv.x / 0.17, (y + 0.02) / 0.115)));
    a = max(a, body) * i.color.a * seenFar(i.pos, i.depth);
    float3 c = i.color.rgb * (0.78 + 0.35 * saturate(y - wing + 0.5));
    float f = 1 - exp(-i.depth / pitch.w * (1 + 5 * sky_.w));
    return float4(lerp(c, airColor(0.5), f) * a, a);
}
float4 PSPetal(Mote i) : SV_Target {
    float2 u = i.uv;
    float r = length(float2(u.x, u.y * (1.15 + 0.35 * u.x))), a = smoothstep(1.0, 0.86, r) * i.color.a * seenNear(i.pos, i.depth);
    return float4(i.color.rgb * (0.80 + 0.30 * u.x + 0.10 * abs(u.y)) * a, a);
}
float4 PSMoteNear(Mote i) : SV_Target {
    float see = seenNear(i.pos, i.depth), r = dot(i.uv, i.uv);
    if (i.life.x < 1.5) return float4(i.color.rgb * smoothstep(1, 0, r) * see, 0);
    float a = smoothstep(1.0, 0.55, length(float2(i.uv.x, i.uv.y * (1.2 - 0.5 * abs(i.uv.x))))) * i.color.a * see;
    return float4(i.color.rgb * a, a);
}

// ------------------------------------------------------------------ the great shade umbrellas of Madinah: 25.5 m wide, 15.3 m high when open, 21.7 m when closed
cbuffer Shade : register(b6) { float4 umbrella; };  // how far open, how many; the first row, distance of the rows
struct Canopy { float4 pos : SV_Position; float3 at : TEXCOORD0; float2 uv : TEXCOORD1; float depth : TEXCOORD2; nointerpolation float2 kind : TEXCOORD3; };
float3 canopyAt(float2 g, float open) {  // g: -1 to 1 across the cloth
    g += 1e-4;  // the very middle has no direction
    float m = max(abs(g.x), abs(g.y)), a = atan2(g.y, g.x);
    float3 wide = float3(g * 12.45, 13.1 + 2.2 * pow(m, 0.55) - 0.55 * g.x * g.x * g.y * g.y);
    float fold = 1 + 0.30 * cos(a * 12) * (0.35 + 0.65 * m), r = (0.32 + 0.98 * sin(3.1416 * pow(m, 0.62))) * fold;
    float3 closed = float3(float2(cos(a), sin(a)) * r, 8.4 + 12.9 * m);
    float o = saturate(open);
    float3 p = lerp(closed, wide, o * o * (3 - 2 * o));
    p.z += 3.2 * sin(3.1416 * o) * m;  // the arms swing up and over
    return p;
}
float2 umbrellaPlace(float n, out float lag) {  // the same courts as in the picture: rows of 25.5 m
    float row = floor(n / 13), col = n - row * 13 - 6;
    lag = hash1(n + 2) * 0.5;
    return float2(col * 25.5 + 6, umbrella.z - row * umbrella.w);
}
Canopy VSCanopy(uint id : SV_VertexID) {
    const uint N = 12, cloth = N * N, all = cloth + 8;
    uint quad = id / 6, one = quad % all;
    float2 q = PQ[id % 6];
    float lag, n = quad / all;
    float2 at = umbrellaPlace(n, lag);
    float open = saturate(umbrella.x * 1.5 - lag);
    Canopy o;
    float3 p;
    if (one < cloth) {
        float2 g = (float2(one % N, one / N) + q) / N * 2 - 1;
        p = canopyAt(g, open), p.z += 0.07 * sky_.z * open * sin(step_.w * 1.7 + g.x * 3 + n) * dot(g, g), o.uv = g, o.kind = float2(0, open);
    } else {  // the mast
        float a = (float(one - cloth) + q.x) / 8 * 6.28318, r = q.y < 0.5 ? 0.62 : 0.40;
        p = float3(r * cos(a), r * sin(a), q.y * 13.4), o.uv = float2(a, q.y), o.kind = float2(1, open);
    }
    p.xy += at;
    float3 e = fromEye(p);
    Walker w = showWalker(e);
    o.pos = e.y > 2 ? w.pos : float4(9, 9, 9, 1), o.at = float3(e.x, e.y, p.z), o.depth = w.depth;
    o.pos.z = saturate(w.depth / 600);
    return o;
}
float4 PSCanopy(Canopy i) : SV_Target {
    float3 n = normalize(cross(ddx(i.at), ddy(i.at)) + float3(0, 0, 1e-9));
    if (n.z < 0) n = -n;
    float3 color = float3(0.74, 0.69, 0.58);
    if (i.kind.x < 0.5) {  // cream cloth with a blue and gold border and a star in the middle
        float m = max(abs(i.uv.x), abs(i.uv.y)), d = abs(i.uv.x) + abs(i.uv.y);
        float line_ = smoothstep(0.012, 0.004, abs(m - 0.88)) + smoothstep(0.012, 0.004, abs(m - 0.70)) + smoothstep(0.016, 0.005, abs(d - 0.62)) + smoothstep(0.014, 0.005, abs(m - 0.44));
        color = lerp(color, float3(0.16, 0.25, 0.33), saturate(line_) * 0.75);
        float2 b = frac(i.uv * 9) - 0.5;
        color = lerp(color, float3(0.50, 0.35, 0.14), smoothstep(0.17, 0.12, abs(b.x) + abs(b.y)) * step(0.72, m) * step(m, 0.86) * 0.85);
        color *= 1 - 0.20 * smoothstep(0.020, 0.0, min(abs(i.uv.x), abs(i.uv.y))) - 0.13 * smoothstep(0.020, 0.0, abs(abs(i.uv.x) - abs(i.uv.y)));  // the arms under the cloth
    } else color = float3(0.70, 0.64, 0.52) * (0.75 + 0.25 * cos(i.uv.x - 0.6)) * (i.uv.y < 0.12 ? 0.8 : 1);
    float3 sun = normalize(float3(-shadow_.xy, 1.68));
    float falls = saturate(dot(n, sun));
    float3 c = color * (dayLight.rgb * dayLight.w * (0.42 + 0.30 * n.z) + sunLight.rgb * (0.30 * falls + 0.06) + mixes.x * float3(0.34, 0.27, 0.18) * (0.55 + 0.45 * (1 - n.z)) + float3(0.018, 0.025, 0.043) * mixes.w * (1 - dayLight.w) + float3(0.4, 0.48, 0.65) * more.z);
    if (i.kind.x > 0.5) c += float3(2.4, 1.9, 1.25) * mixes.x * smoothstep(0.03, 0.0, abs(i.uv.y - 0.46));  // the ring of light on the mast
    clip(farDepth.SampleLevel(Point, farPlace(i.pos.xy * screen.zw), 0) - i.depth + 2);
    return float4(c, 1);
}
Canopy VSCanopyShade(uint id : SV_VertexID) {  // the shade they give to the court
    float lag;
    float2 q = MQ[id % 6], at = umbrellaPlace(id / 6, lag);
    float open = saturate(umbrella.x * 1.5 - lag);
    float3 e = fromEye(float3(at + q * lerp(1.6, 12.6, open), 0.03));
    e.xy += shadow_.xy / 1.68 * 14.2;
    Walker w = showWalker(e);
    Canopy o;
    o.pos = e.y > 2 ? w.pos : float4(9, 9, 9, 1), o.at = e, o.uv = q, o.depth = w.depth, o.kind = float2(0, open);
    return o;
}
float4 PSCanopyShade(Canopy i) : SV_Target {
    clip(farDepth.SampleLevel(Point, farPlace(i.pos.xy * screen.zw), 0) - i.depth + 1.6);
    float2 d = abs(i.uv);
    return float4(0, 0, 0, smoothstep(1.0, 0.94, max(d.x, d.y)) * (0.16 + 0.52 * shadow_.z) * i.kind.y * dayLight.w);
}
