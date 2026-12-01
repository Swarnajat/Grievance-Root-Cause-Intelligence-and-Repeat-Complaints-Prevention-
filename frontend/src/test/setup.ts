import '@testing-library/jest-dom/vitest';

// Provide ResizeObserver stub for Recharts in jsdom
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

globalThis.ResizeObserver = ResizeObserverStub;
