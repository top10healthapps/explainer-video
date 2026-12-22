// Final-raster overlay. Project geographic waypoints before calling.
export function drawCourse(ctx, row, width, height, progress, linear = false) {
  const points = row.routePoints.map(([x, y]) => [x * width, y * height]);
  const lengths = points.slice(1).map(([x, y], i) =>
    Math.hypot(x - points[i][0], y - points[i][1]));
  const total = lengths.reduce((a, b) => a + b, 0);
  if (!(total > 0) || !Number.isFinite(progress)) throw Error('Invalid course');
  const t = Math.min(1, Math.max(0, progress));
  let remaining = total * (linear ? t : t * t * (3 - 2 * t));
  const active = [points[0]];
  for (const [i, length] of lengths.entries()) {
    if (!length) continue;
    const p = Math.min(1, remaining / length);
    active.push(points[i].map((x, j) => x + (points[i+1][j] - x) * p));
    remaining -= length;
    if (remaining <= 0) break;
  }
  const scale = Math.min(width, height) / 1080;
  const stroke = (path, color, weight) => {
    ctx.beginPath();
    ctx.moveTo(...path[0]);
    for (const point of path.slice(1)) ctx.lineTo(...point);
    ctx.strokeStyle = color;
    ctx.lineWidth = weight * scale;
    ctx.stroke();
  };
  ctx.save();
  ctx.lineCap = ctx.lineJoin = 'round';
  stroke(points, '#051120', 22);
  stroke(points, '#e4edf7', 9);
  stroke(active, '#ffc233', 12);
  const [x, y] = active.at(-1);
  const r = 155 * scale;
  const glow = ctx.createRadialGradient(x, y, 0, x, y, r);
  glow.addColorStop(0, 'rgba(255,194,51,.48)');
  glow.addColorStop(1, 'rgba(255,194,51,0)');
  ctx.fillStyle = glow;
  ctx.fillRect(x-r, y-r, r*2, r*2);
  for (const point of [points[0], points.at(-1), [x, y]]) {
    ctx.beginPath();
    ctx.arc(...point, 16 * scale, 0, 2 * Math.PI);
    ctx.strokeStyle = '#081320';
    ctx.lineWidth = 8 * scale;
    ctx.stroke();
    ctx.fillStyle = '#ffca45';
    ctx.fill();
  }
  ctx.restore();
  return [x, y];
}
