import { useEffect, useRef, useState } from 'react';
import './dashboard-panels.css';

const storageKey = 'billtrack.dashboard.panels.v1';
const keys = ['attention', 'overdue', 'upcoming'];
const defaults = { attention: { wide: true, height: 290 }, overdue: { wide: false, height: 330 }, upcoming: { wide: false, height: 330 } };
const clamp = height => Math.max(220, Math.min(900, height));
const steps = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 };

function loadLayout() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    const order = Array.isArray(saved?.order)
      ? [...new Set(saved.order.filter(key => keys.includes(key)).concat(keys))] : keys;
    const sizes = Object.fromEntries(keys.map(key => {
      const size = saved?.sizes?.[key];
      return [key, {
        wide: typeof size?.wide === 'boolean' ? size.wide : defaults[key].wide,
        height: Number.isFinite(size?.height) ? clamp(size.height) : defaults[key].height,
      }];
    }));
    return { order, sizes };
  } catch {
    return { order: keys, sizes: defaults };
  }
}

export function DashboardPanels({ panels }) {
  const [layout, setLayout] = useState(loadLayout);
  const [target, setTarget] = useState(null);
  const gesture = useRef(null);
  const grid = useRef(null);
  const visible = layout.order.filter(key => panels[key]?.content);

  useEffect(() => {
    try { localStorage.setItem(storageKey, JSON.stringify(layout)); } catch {}
  }, [layout]);

  useEffect(() => () => gesture.current?.abort(), []);

  const move = (key, to) => {
    if (!to || key === to) return;
    setLayout(previous => {
      const order = previous.order.filter(item => item !== key);
      order.splice(previous.order.indexOf(to), 0, key);
      return { ...previous, order };
    });
  };
  const resize = (key, size) => setLayout(previous => ({
    ...previous, sizes: { ...previous.sizes, [key]: size },
  }));
  const hit = event => {
    const panel = document.elementFromPoint(event.clientX, event.clientY)?.closest('[data-dashboard-panel]');
    return panel && grid.current.contains(panel) ? panel.dataset.dashboardPanel : null;
  };
  const handleProps = (key, operation) => ({
    onPointerDown: event => {
      if (event.button !== 0) return;
      gesture.current?.abort();
      const controller = new AbortController();
      gesture.current = controller;
      const { pointerId, clientX: x, clientY: y } = event;
      const start = layout.sizes[key];
      const options = { signal: controller.signal };
      window.addEventListener('pointermove', pointer => {
        if (pointer.pointerId !== pointerId) return;
        if (operation === 'move') {
          setTarget(hit(pointer));
        } else {
          const dx = pointer.clientX - x;
          resize(key, {
            wide: dx > 60 ? true : dx < -60 ? false : start.wide,
            height: clamp(start.height + pointer.clientY - y),
          });
        }
      }, options);
      const finish = pointer => {
        if (pointer.pointerId !== pointerId) return;
        if (pointer.type === 'pointerup' && operation === 'move') move(key, hit(pointer));
        controller.abort();
        gesture.current = null;
        setTarget(null);
      };
      window.addEventListener('pointerup', finish, options);
      window.addEventListener('pointercancel', finish, options);
    },
    onKeyDown: event => {
      const step = steps[event.key];
      if (!step) return;
      event.preventDefault();
      if (operation === 'move') {
        move(key, visible[visible.indexOf(key) + step]);
      } else {
        const size = layout.sizes[key];
        resize(key, ['ArrowLeft', 'ArrowRight'].includes(event.key)
          ? { ...size, wide: step > 0 }
          : { ...size, height: clamp(size.height + step * 24) });
      }
    },
  });

  return <div className="dashboard-sections dashboard-panels" ref={grid}>
    {visible.map(key => {
      const { label, content } = panels[key];
      const { wide, height } = layout.sizes[key];
      return <div key={key} className="dashboard-panel" data-dashboard-panel={key}
        data-wide={wide} data-drop-target={target === key} style={{ height }}>
        <button type="button" className="dashboard-panel-handle dashboard-panel-move"
          aria-label={'Move ' + label} title="Drag to move, or use the arrow keys" {...handleProps(key, 'move')}>
          <svg viewBox="0 0 18 18" width="16" height="16" aria-hidden="true" fill="currentColor">
            <circle cx="6" cy="4" r="1.3" /><circle cx="12" cy="4" r="1.3" />
            <circle cx="6" cy="9" r="1.3" /><circle cx="12" cy="9" r="1.3" />
            <circle cx="6" cy="14" r="1.3" /><circle cx="12" cy="14" r="1.3" />
          </svg>
        </button>
        {content}
        <button type="button" className="dashboard-panel-handle dashboard-panel-resize"
          aria-label={'Resize ' + label} title="Drag to resize, or use the arrow keys" {...handleProps(key, 'resize')}>
          <svg viewBox="0 0 18 18" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round">
            <path d="M4 14 14 4m-5 10 5-5" />
          </svg>
        </button>
      </div>;
    })}
  </div>;
}
