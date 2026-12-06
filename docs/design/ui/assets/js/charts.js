/* =========================================================================
   问津 · 轻量 SVG 图表（无外部依赖）
   单系列为主；细线、10% 面积、实线网格、端点直标、悬停十字线。
   ========================================================================= */
(function () {
  'use strict';
  const C = window.CS;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function svgEl(tag, attrs = {}) {
    const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
    return el;
  }

  function niceMax(max) {
    if (max <= 10) return 10;
    const pow = Math.pow(10, Math.floor(Math.log10(max)));
    const n = max / pow;
    const step = n <= 1.2 ? 1.2 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10;
    return step * pow;
  }

  function areaChart(host, data, opts = {}) {
    if (!host) return;
    const {
      color = 'var(--viz-1)', valueKey = 'v', labelKey = 'date',
      height = 220, yFormat = (v) => C.fmtNum(v), unit = '',
      endLabel = true, yTicks = 4, animate = true, ariaLabel = '趋势图', maxValue = null
    } = opts;
    host.innerHTML = '';
    host.classList.add('viz');
    const W = 760;
    const H = height;
    const pad = { l: 44, r: 30, t: 18, b: 28 };
    const values = data.map(d => Number(d[valueKey]));
    const maxV = maxValue !== null ? maxValue : niceMax(Math.max(...values) * 1.12);
    const minV = 0;
    const plotW = W - pad.l - pad.r;
    const plotH = H - pad.t - pad.b;
    const x = i => pad.l + (data.length === 1 ? plotW / 2 : (i / (data.length - 1)) * plotW);
    const y = v => pad.t + plotH - ((v - minV) / (maxV - minV)) * plotH;

    const svg = svgEl('svg', {
      viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': ariaLabel,
      preserveAspectRatio: 'none', class: 'viz-svg'
    });

    // gridlines + y labels
    for (let i = 0; i <= yTicks; i++) {
      const val = minV + ((maxV - minV) / yTicks) * i;
      const yy = y(val);
      svg.appendChild(svgEl('line', {
        x1: pad.l, x2: W - pad.r, y1: yy, y2: yy,
        stroke: 'var(--viz-grid)', 'stroke-width': 1
      }));
      const t = svgEl('text', {
        x: pad.l - 10, y: yy + 3.5, 'text-anchor': 'end',
        fill: 'var(--text-3)', 'font-size': 10, 'font-family': 'var(--font-sans)'
      });
      t.textContent = yFormat(val);
      svg.appendChild(t);
    }

    // x labels (up to 7)
    const tickEvery = Math.max(1, Math.ceil(data.length / 7));
    data.forEach((d, i) => {
      if (i % tickEvery !== 0 && i !== data.length - 1) return;
      const t = svgEl('text', {
        x: x(i), y: H - 8, 'text-anchor': i === 0 ? 'start' : i === data.length - 1 ? 'end' : 'middle',
        fill: 'var(--text-3)', 'font-size': 10, 'font-family': 'var(--font-sans)'
      });
      t.textContent = d[labelKey];
      svg.appendChild(t);
    });

    const linePoints = data.map((d, i) => `${x(i)},${y(Number(d[valueKey]))}`).join(' ');
    const areaPoints = `${x(0)},${pad.t + plotH} ${linePoints} ${x(data.length - 1)},${pad.t + plotH}`;

    const area = svgEl('polygon', {
      points: areaPoints, fill: color, opacity: 0.1
    });
    const line = svgEl('polyline', {
      points: linePoints, fill: 'none', stroke: color, 'stroke-width': 2,
      'stroke-linecap': 'round', 'stroke-linejoin': 'round'
    });
    svg.appendChild(area);
    svg.appendChild(line);

    // endpoint dot + direct label
    const lastX = x(data.length - 1);
    const lastY = y(Number(data[data.length - 1][valueKey]));
    svg.appendChild(svgEl('circle', {
      cx: lastX, cy: lastY, r: 4.5, fill: color,
      stroke: 'var(--surface)', 'stroke-width': 2
    }));
    if (endLabel) {
      const label = svgEl('text', {
        x: lastX - 4, y: lastY - 14, 'text-anchor': 'end',
        fill: 'var(--text)', 'font-size': 11.5, 'font-weight': 600,
        'font-family': 'var(--font-sans)'
      });
      label.textContent = `${yFormat(Number(data[data.length - 1][valueKey]))}${unit}`;
      svg.appendChild(label);
    }

    // hover layer
    const cross = svgEl('line', {
      y1: pad.t, y2: pad.t + plotH, stroke: 'var(--line-strong)', 'stroke-width': 1, opacity: 0
    });
    const hoverDot = svgEl('circle', {
      r: 5, fill: color, stroke: 'var(--surface)', 'stroke-width': 2, opacity: 0
    });
    svg.appendChild(cross);
    svg.appendChild(hoverDot);
    const hit = svgEl('rect', {
      x: pad.l, y: pad.t, width: plotW, height: plotH, fill: 'transparent', style: 'cursor:crosshair'
    });
    svg.appendChild(hit);

    host.appendChild(svg);
    const tip = document.createElement('div');
    tip.className = 'viz-tip';
    tip.hidden = true;
    host.appendChild(tip);

    hit.addEventListener('pointermove', (e) => {
      const rect = svg.getBoundingClientRect();
      const px = ((e.clientX - rect.left) / rect.width) * W;
      const ratio = Math.min(1, Math.max(0, (px - pad.l) / plotW));
      const idx = Math.round(ratio * (data.length - 1));
      const d = data[idx];
      const cx = x(idx);
      const cy = y(Number(d[valueKey]));
      cross.setAttribute('x1', cx); cross.setAttribute('x2', cx); cross.setAttribute('opacity', 1);
      hoverDot.setAttribute('cx', cx); hoverDot.setAttribute('cy', cy); hoverDot.setAttribute('opacity', 1);
      tip.hidden = false;
      tip.innerHTML = `<span class="viz-tip-label">${d[labelKey]}</span><strong>${yFormat(Number(d[valueKey]))}${unit}</strong>`;
      const left = (cx / W) * rect.width;
      tip.style.left = `${Math.min(Math.max(left, 50), rect.width - 50)}px`;
      tip.style.top = `${(cy / H) * rect.height - 12}px`;
    });
    hit.addEventListener('pointerleave', () => {
      cross.setAttribute('opacity', 0);
      hoverDot.setAttribute('opacity', 0);
      tip.hidden = true;
    });

    if (animate && !reduceMotion) {
      try {
        const len = line.getTotalLength();
        line.style.strokeDasharray = String(len);
        line.style.strokeDashoffset = String(len);
        line.style.transition = 'stroke-dashoffset 900ms cubic-bezier(.22,.61,.36,1)';
        area.style.opacity = '0';
        area.style.transition = 'opacity 700ms ease 220ms';
        requestAnimationFrame(() => {
          line.style.strokeDashoffset = '0';
          area.style.opacity = '0.1';
        });
      } catch (e) { /* noop */ }
    }
  }

  function lineChart(host, data, opts = {}) {
    const { threshold = null, thresholdLabel = '', unit = 's', yFormat = (v) => `${Number(v).toFixed(1)}s` } = opts;
    const values = data.map(d => Number(d.v));
    const maxV = niceMax(Math.max(...values, threshold || 0) * 1.12);
    // 复用 areaChart 的绘制，叠加阈值线（阈值线为阈值而非网格线，允许虚线）
    areaChart(host, data, {
      ...opts,
      maxValue: maxV,
      yFormat: (v) => `${Number(v).toFixed(1)}${unit}`,
      ariaLabel: opts.ariaLabel || '延迟趋势图'
    });
    if (threshold !== null) {
      const svg = host.querySelector('svg');
      if (svg) {
        const W = 760;
        const H = Number(svg.getAttribute('viewBox').split(' ')[3]);
        const pad = { l: 44, r: 30, t: 18, b: 28 };
        const yy = pad.t + (H - pad.t - pad.b) - (threshold / maxV) * (H - pad.t - pad.b);
        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', pad.l); line.setAttribute('x2', W - pad.r);
        line.setAttribute('y1', yy); line.setAttribute('y2', yy);
        line.setAttribute('stroke', 'var(--rose)'); line.setAttribute('stroke-width', '1');
        line.setAttribute('stroke-dasharray', '5 5'); line.setAttribute('opacity', '.7');
        const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        text.setAttribute('x', W - pad.r); text.setAttribute('y', yy - 6);
        text.setAttribute('text-anchor', 'end');
        text.setAttribute('fill', 'var(--text-3)');
        text.setAttribute('font-size', '10'); text.setAttribute('font-family', 'var(--font-sans)');
        text.textContent = thresholdLabel;
        g.appendChild(line); g.appendChild(text);
        svg.appendChild(g);
      }
    }
  }

  function rankedBars(host, items, opts = {}) {
    if (!host) return;
    const { valueKey = 'pct', nameKey = 'name', color = 'var(--viz-1)', max = 100, unit = '%', subKey = null } = opts;
    const maxV = Math.max(...items.map(i => Number(i[valueKey])), 1);
    const scale = Math.max(max, maxV);
    host.innerHTML = `<div class="rank-bars">${items.map((item, idx) => `
      <div class="rank-row" style="--d:${idx * 40}ms">
        <span class="rank-name" title="${C.escapeHtml(item[nameKey])}">${C.escapeHtml(item[nameKey])}</span>
        <span class="rank-track"><span class="rank-fill" style="width:${(Number(item[valueKey]) / scale) * 100}%;background:${color}"></span></span>
        <span class="rank-value">${Number(item[valueKey]).toFixed(unit === '%' ? 1 : 0)}${unit}</span>
      </div>`).join('')}</div>`;
  }

  function meterList(host, items, opts = {}) {
    if (!host) return;
    const { color = 'var(--viz-2)', valueKey = 'pct', nameKey = 'name', suffix = '%' } = opts;
    host.innerHTML = `<div class="meter-list">${items.map(item => `
      <div class="meter-row">
        <div class="meter-line"><span class="meter-name">${C.escapeHtml(item[nameKey])}</span><span class="meter-value">${Number(item[valueKey]).toFixed(1)}${suffix}</span></div>
        <div class="meter-track"><span class="meter-fill" style="width:${Math.min(100, Number(item[valueKey]))}%;background:${color}"></span></div>
      </div>`).join('')}</div>`;
  }

  function sparkline(host, values, opts = {}) {
    if (!host) return;
    const { color = 'var(--viz-1)', width = 92, height = 28 } = opts;
    const max = Math.max(...values);
    const min = Math.min(...values);
    const range = max - min || 1;
    const pts = values.map((v, i) => {
      const x = (i / (values.length - 1)) * (width - 4) + 2;
      const y = height - 3 - ((v - min) / range) * (height - 6);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');
    const last = pts.split(' ').pop().split(',');
    host.innerHTML = `<svg class="spark" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}" aria-hidden="true">
      <polyline points="${pts}" fill="none" stroke="${color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" opacity=".75"/>
      <circle cx="${last[0]}" cy="${last[1]}" r="2.2" fill="${color}"/>
    </svg>`;
  }

  function dataTable(data, { labelKey = 'date', valueKey = 'v', label = '日期', value = '数值', format = C.fmtNum } = {}) {
    return `<details class="viz-table"><summary>查看数据表</summary>
      <table class="mini-table"><thead><tr><th>${label}</th><th>${value}</th></tr></thead>
      <tbody>${data.map(d => `<tr><td>${d[labelKey]}</td><td class="num">${format(d[valueKey])}</td></tr>`).join('')}</tbody></table>
    </details>`;
  }

  window.CSCharts = { areaChart, lineChart, rankedBars, meterList, sparkline, dataTable };
})();
