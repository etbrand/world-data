/*
 * World Data Dashboard's charts in the browser, for the Python versions
 * (py-shiny and py-dash), which draw with Plotly. Copied into each app by
 * scripts/sync_shared.py: edit shared/js/charts.js, not the copies.
 *
 * Figures come from Python (worlddata_core.charts) with colors that follow
 * the app's light or dark theme written as "var(--cds-...)" (a Carbon token)
 * or "light-dark(#light, #dark)". worlddataCharts.resolveColors(figure)
 * replaces them with real colors, as R's plot_theme_js() does for ECharts.
 *
 * - Dash: a clientside callback passes each figure through resolveColors()
 *   on its way to dcc.Graph, and calls track() so the chart is redrawn when
 *   the theme changes.
 * - Shiny for Python: the output binding at the end draws render_chart
 *   outputs (worlddata/charts.py) with Plotly.react().
 */
(function () {
  'use strict';

  // Where the page's Carbon theme tokens (--cds-*) are defined: the
  // carbonite page element (Dash's Page sets its theme there), else the
  // document (carbon_page() in Shiny sets it on <html>)
  function themeRoot() {
    return document.querySelector('.carbonite-page') || document.documentElement;
  }

  // Whether the theme is dark: a dark --cds-background
  function isDark(css) {
    const hex = css.getPropertyValue('--cds-background').trim().match(/^#(\w\w)(\w\w)(\w\w)/);
    if (!hex) return window.matchMedia('(prefers-color-scheme: dark)').matches;
    const [r, g, b] = hex.slice(1).map(h => parseInt(h, 16));
    return 0.299 * r + 0.587 * g + 0.114 * b < 128;
  }

  function resolveColors(figure) {
    const css = getComputedStyle(themeRoot());
    const dark = isDark(css);
    const resolve = value => {
      if (typeof value === 'string') {
        const token = value.match(/^var\((--[\w-]+)\)$/);
        if (token) return css.getPropertyValue(token[1]).trim() || value;
        const pair = value.match(/^light-dark\((.+), (.+)\)$/);
        if (pair) return dark ? pair[2] : pair[1];
        return value;
      }
      if (Array.isArray(value)) return value.map(resolve);
      if (value && typeof value === 'object') {
        const out = {};
        for (const key in value) out[key] = resolve(value[key]);
        return out;
      }
      return value;
    };
    return resolve(figure);
  }

  // Plotly's options for every chart: no toolbar, resize with the page
  const config = { displayModeBar: false, responsive: true };

  // Charts drawn so far, with their figures as Python built them, to redraw
  // in the other theme's colors
  const tracked = new Map();

  function track(el, figure) {
    if (el && figure) tracked.set(el, figure);
  }

  function draw(el, figure) {
    if (!figure) {
      // Nothing to show (an error, shown elsewhere): keep the space
      el.style.visibility = 'hidden';
      return;
    }
    el.style.visibility = '';
    el.style.height = figure.layout.height + 'px';
    const resolved = resolveColors(figure);
    window.Plotly.react(el, resolved.data, resolved.layout, config);
    track(el, figure);
  }

  // The system's light/dark setting changed: once the page's theme has
  // followed, redraw every chart in its colors
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
    setTimeout(() => {
      for (const [el, figure] of tracked) {
        if (!el.isConnected) {
          tracked.delete(el);
          continue;
        }
        const resolved = resolveColors(figure);
        window.Plotly.react(el, resolved.data, resolved.layout, config);
      }
    }, 50);
  });

  window.worlddataCharts = { resolveColors: resolveColors, track: track, draw: draw };

  // Shiny for Python: an output for render_chart
  if (window.Shiny && window.Shiny.OutputBinding) {
    const binding = new window.Shiny.OutputBinding();
    binding.find = scope => window.jQuery(scope).find('.worlddata-chart');
    binding.renderValue = (el, figure) => draw(el, figure);
    binding.renderError = el => { el.style.visibility = 'hidden'; };
    binding.clearError = el => { el.style.visibility = ''; };
    window.Shiny.outputBindings.register(binding, 'worlddata.chart');
  }
})();
