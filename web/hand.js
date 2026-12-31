// Replay only. MuJoCo supplies each body's position and orientation in metres
// and WXYZ quaternions. Nothing here changes a joint target or a score.

const vertexShader = `#version 300 es
layout(location = 0) in vec3 point;
layout(location = 1) in vec3 normal;
layout(location = 2) in float body;
layout(location = 3) in float material;

uniform vec3 centre[24], target;
uniform vec4 rotation[24];
uniform mat3 camera;
uniform float distanceToTarget, radius;
uniform vec2 scale;
out vec3 world, surface, view;
out float along;
flat out int kind;

vec3 rotate(vec4 q, vec3 v) {
  return v + 2.0 * cross(q.yzw, cross(q.yzw, v) + q.x * v);
}

void main() {
  kind = int(material);
  along = point.x;
  world = point;
  surface = normal;
  if (kind != 3) {
    int i = int(body);
    if (kind == 2) world.yz *= radius;
    world = centre[i] + rotate(rotation[i], world);
    surface = rotate(rotation[i], normal);
  }
  view = target + camera[2] * distanceToTarget - world;
  vec3 eye = view * camera;
  gl_Position = vec4(-eye.xy * scale, eye.z * 1.01 - 0.04, eye.z);
}`;

const fragmentShader = `#version 300 es
precision highp float;
precision highp int;
in vec3 world, surface, view;
in float along;
flat in int kind;
uniform vec3 centre[24];
uniform vec4 rotation[24];
uniform float radius;
out vec4 pixel;

// Distance to the pen's centre line, for a soft contact shadow.
float penDistance(vec3 p) {
  vec4 q = rotation[23];
  vec3 x = vec3(1.0, 0.0, 0.0);
  vec3 axis = x + 2.0 * cross(q.yzw, cross(q.yzw, x) + q.x * x);
  vec3 delta = p - centre[23];
  return length(delta - axis * clamp(dot(delta, axis), -0.115, 0.115));
}

vec3 floorColour() {
  vec2 p = world.xy - vec2(-0.08, 0.0);
  vec2 grid = world.xy / 0.05; // 5 cm squares
  vec2 line = abs(fract(grid + 0.5) - 0.5) / fwidth(grid);
  float ink = 1.0 - smoothstep(0.0, 1.1, min(line.x, line.y));
  vec3 base = vec3(0.063, 0.106, 0.149);
  vec3 colour = base + exp(-dot(p,p) * 11.0) * (vec3(0.058,0.068,0.080) + 0.07 * ink);
  vec2 offset = p / vec2(0.115, 0.068);
  colour *= 1.0 - 0.68 * exp(-dot(offset, offset));
  float gap = penDistance(vec3(world.xy, centre[23].z));
  return colour * (1.0 - 0.55 * exp(-gap * 60.0 - 12.0 * centre[23].z));
}

void main() {
  if (kind == 3) {
    pixel = vec4(floorColour(), 1.0);
    return;
  }
  vec3 n = normalize(surface), v = normalize(view);
  vec3 light = normalize(vec3(-0.48, -0.55, 1.0));
  vec3 base = kind == 0 ? vec3(0.90, 0.92, 0.92) : vec3(0.17, 0.215, 0.26);
  if (kind == 2) {
    // A marked end makes the direction of rotation visible.
    base = vec3(1.0, 0.325, 0.12);
    if ((along > 0.084 && along < 0.093) || (along > 0.097 && along < 0.1))
      base = vec3(1.0, 0.975, 0.87);
    if (along < -0.106) base = vec3(0.18, 0.22, 0.26);
  }
  float key = max(dot(n, light), 0.0);
  float spec = pow(max(0.0, dot(n, normalize(light + v))), 42.0);
  float rim = pow(1.0 - clamp(dot(v, n), 0.0, 1.0), 3.0);
  vec3 colour = base * (vec3(0.36, 0.41, 0.48) + 0.15 * n.z + 0.55 * key);
  colour += spec * (kind == 1 ? 0.09 : 0.31) + rim * vec3(0.21, 0.27, 0.34);
  if (kind != 2) colour *= 0.52 + 0.48 * smoothstep(radius, 0.032, penDistance(world));
  pixel = vec4(colour, 1.0);
}`;

// Store the hand, a 230 mm cylinder and ground in one static vertex buffer.
// Only the 24 rigid transforms change during playback.
function geometry(meshes) {
  const data = [],
    indices = [];
  for (const { body, vertices, faces, pad } of meshes) {
    const first = data.length / 8;
    const normals = new Float32Array(vertices.length);
    for (let i = 0; i < faces.length; i += 3) {
      const a = faces[i] * 3,
        b = faces[i + 1] * 3,
        c = faces[i + 2] * 3;
      const u = [0, 1, 2].map((j) => vertices[b + j] - vertices[a + j]);
      const v = [0, 1, 2].map((j) => vertices[c + j] - vertices[a + j]);
      for (const j of [a, b, c]) {
        normals[j] += u[1] * v[2] - u[2] * v[1];
        normals[j + 1] += u[2] * v[0] - u[0] * v[2];
        normals[j + 2] += u[0] * v[1] - u[1] * v[0];
      }
    }
    for (let j = 0; j < vertices.length; j += 3) {
      const n = normals.subarray(j, j + 3);
      const length = Math.hypot(...n) || 1;
      data.push(
        vertices[j],
        vertices[j + 1],
        vertices[j + 2],
        n[0] / length,
        n[1] / length,
        n[2] / length,
        body - 1,
        pad ? 1 : 0,
      );
    }
    for (const i of faces) indices.push(first + i);
  }
  const pen = data.length / 8;
  for (let i = 0; i <= 48; i++) {
    const angle = (i * Math.PI) / 24;
    const y = Math.cos(angle),
      z = Math.sin(angle);
    for (const side of [-1, 1]) {
      data.push(side * 0.115, y, z, 0, y, z, 23, 2);
      data.push(side * 0.115, y, z, side, 0, 0, 23, 2);
    }
    const j = pen + 4 * i;
    if (i) indices.push(j - 4, j, j + 2, j - 4, j + 2, j - 2);
    if (i > 1) indices.push(pen + 1, j + 1, j - 3, pen + 3, j - 1, j + 3);
  }
  const floor = data.length / 8;
  for (const x of [-5, 5]) for (const y of [-5, 5]) data.push(x, y, 0, 0, 0, 1, 0, 3);
  indices.push(floor, floor + 2, floor + 1, floor + 1, floor + 2, floor + 3);
  return { data: new Float32Array(data), indices: new Uint16Array(indices) };
}

export function createHand(canvas, meshes) {
  const gl = canvas.getContext("webgl2", { antialias: true, alpha: false });
  if (!gl)
    throw new Error(
      "3D replay needs WebGL 2. Enable hardware acceleration or try another browser.",
    );
  const program = gl.createProgram();
  for (const [type, code] of [
    [gl.VERTEX_SHADER, vertexShader],
    [gl.FRAGMENT_SHADER, fragmentShader],
  ]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS))
      throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS))
    throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  const { data, indices } = geometry(meshes);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
  [0, 3, 6, 7].forEach((offset, i) => {
    gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(i, i < 2 ? 3 : 1, gl.FLOAT, false, 32, offset * 4);
  });
  const uniforms = {};
  for (const name of [
    "centre",
    "rotation",
    "radius",
    "camera",
    "target",
    "distanceToTarget",
    "scale",
  ]) {
    uniforms[name] = gl.getUniformLocation(program, name);
  }
  const centres = new Float32Array(24 * 3),
    rotations = new Float32Array(24 * 4);
  let azimuth,
    elevation,
    zoom,
    loaded = false;

  function render() {
    if (!loaded || !canvas.clientWidth || !canvas.clientHeight) return;
    const density = Math.min(devicePixelRatio, 2);
    const width = Math.round(canvas.clientWidth * density),
      height = Math.round(canvas.clientHeight * density);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    gl.viewport(0, 0, width, height);
    const c = Math.cos(azimuth),
      s = Math.sin(azimuth);
    const h = Math.cos(elevation),
      v = Math.sin(elevation);
    gl.uniformMatrix3fv(uniforms.camera, false, [-s, c, 0, -c * v, -s * v, h, c * h, s * h, v]);
    // Pull back during the fall. Keep the camera fixed once the pen reaches the hand.
    const drop = Math.max(0, centres[71] - 0.17);
    const distance = 0.59 + 2.5 * drop;
    const span = Math.max(0.285, (0.34 * height) / width) + 1.35 * drop;
    const scale = (2 * distance * zoom) / span;
    gl.uniform3f(uniforms.target, -0.095, 0, 0.11 + drop * 0.57);
    gl.uniform1f(uniforms.distanceToTarget, distance);
    gl.uniform2f(uniforms.scale, (scale * height) / width, scale);
    gl.clearColor(0.063, 0.106, 0.149, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);
  }

  function draw(frame, radius) {
    for (let i = 0; i < 24; i++) {
      centres.set(frame.subarray(7 * i, 7 * i + 3), 3 * i);
      rotations.set(frame.subarray(7 * i + 3, 7 * i + 7), 4 * i);
    }
    gl.uniform3fv(uniforms.centre, centres);
    gl.uniform4fv(uniforms.rotation, rotations);
    gl.uniform1f(uniforms.radius, radius);
    loaded = true;
    render();
  }

  function reset() {
    azimuth = -0.93;
    elevation = 0.83;
    zoom = 1;
    render();
  }
  reset();
  canvas.style.touchAction = "none";
  canvas.style.cursor = "grab";
  canvas.onpointerdown = (event) => {
    canvas.setPointerCapture(event.pointerId);
    canvas.style.cursor = "grabbing";
  };
  canvas.onlostpointercapture = () => {
    canvas.style.cursor = "grab";
  };
  canvas.onpointermove = (event) => {
    if (!canvas.hasPointerCapture(event.pointerId)) return;
    azimuth -= event.movementX * 0.009;
    elevation = Math.min(1.56, Math.max(0.18, elevation + event.movementY * 0.009));
    render();
  };
  canvas.onwheel = (event) => {
    event.preventDefault();
    zoom = Math.min(2.6, Math.max(0.65, zoom * Math.exp(-event.deltaY * 0.0015)));
    render();
  };
  canvas.ondblclick = reset;
  new ResizeObserver(render).observe(canvas);
  return { draw, reset };
}
