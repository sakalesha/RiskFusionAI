import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import '@testing-library/jest-dom';
import Dashboard from '../Dashboard';

// Mock the MapComponent since leaflet causes issues in jsdom without proper setup
vi.mock('../MapComponent', () => ({
  default: () => <div data-testid="mock-map">Map Component</div>
}));

// Mock the logger
vi.mock('../utils/logger', () => ({
  logger: {
    info: vi.fn(),
    warn: vi.fn(),
    error: vi.fn(),
    fatal: vi.fn(),
    interaction: vi.fn(),
    sendTelemetry: vi.fn()
  }
}));

// Mock fetch globally
globalThis.fetch = vi.fn();

// Mock WebSocket
class MockWebSocket {
  onopen: () => void = () => {};
  onmessage: (event: any) => void = () => {};
  onclose: () => void = () => {};
  onerror: () => void = () => {};
  close = vi.fn();
  send = vi.fn();

  constructor(_url: string) {
    setTimeout(() => this.onopen(), 0);
  }
}
globalThis.WebSocket = MockWebSocket as any;

describe('Dashboard Component', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders loading state initially', () => {
    render(<Dashboard />);
    expect(screen.getByText('Loading RiskFusion Intelligence Engine...')).toBeInTheDocument();
  });

  it('renders STATISTICAL ANOMALY FLAGGED for pure anomalies', async () => {
    let wsInstance: MockWebSocket;
    globalThis.WebSocket = class extends MockWebSocket {
      constructor(_url: string) {
        super(_url);
        wsInstance = this;
      }
    } as any;

    render(<Dashboard />);
    
    // Wait for connection to open
    await waitFor(() => expect(wsInstance).toBeDefined());
    
    // Push a pure anomaly payload (no rule_trace)
    const payload = {
      state: { sensors: [], active_permits: [] },
      analysis: {
        risk_detected: true,
        risk_level: 'medium',
        confidence: 0.85,
        reason: 'High-confidence statistical anomaly detected.',
        rule_trace: [] // Empty trace = pure anomaly
      },
      recent_actions: []
    };



    act(() => {
      wsInstance!.onmessage({ data: JSON.stringify(payload) });
    });

    await waitFor(() => {
      expect(screen.getByText('STATISTICAL ANOMALY FLAGGED')).toBeInTheDocument();
    });
    
    // Also verify confirm/reject buttons appear
    expect(screen.getByText('Confirm as Real Risk')).toBeInTheDocument();
    expect(screen.getByText('Reject as False Alarm')).toBeInTheDocument();
  });

  it('renders Stale Data UI when no payload arrives within 10 seconds', async () => {
    vi.useFakeTimers();
    let wsInstance: MockWebSocket;
    globalThis.WebSocket = class extends MockWebSocket {
      constructor(_url: string) {
        super(_url);
        wsInstance = this;
      }
    } as any;



    render(<Dashboard />);
    
    act(() => {
      vi.advanceTimersByTime(10);
    });
    
    // Push an initial payload
    act(() => {
      wsInstance!.onmessage({ data: JSON.stringify({
        state: { sensors: [], active_permits: [] },
        analysis: { risk_detected: false, risk_level: 'none', reason: 'Nominal' },
        recent_actions: []
      })});
    });

    expect(screen.getByText('ALL SYSTEMS NOMINAL')).toBeInTheDocument();

    // Advance time by 12 seconds
    act(() => {
      vi.advanceTimersByTime(12000);
    });

    expect(screen.getByText('CONNECTION LOST - STALE DATA')).toBeInTheDocument();
    
    vi.useRealTimers();
  });

  it('handles feedback idempotency correctly', async () => {
    let wsInstance: MockWebSocket;
    globalThis.WebSocket = class extends MockWebSocket {
      constructor(_url: string) {
        super(_url);
        wsInstance = this;
      }
    } as any;

    render(<Dashboard />);
    await waitFor(() => expect(wsInstance).toBeDefined());
    


    act(() => {
      wsInstance!.onmessage({ data: JSON.stringify({
        state: { sensors: [{ zone: 'A', type: 'gas_h2s', value: 10, threshold: 5 }], active_permits: [] },
        analysis: {
          risk_detected: true,
          risk_level: 'medium',
          confidence: 0.9,
          reason: 'Anomaly',
          rule_trace: []
        },
        recent_actions: []
      })});
    });

    await waitFor(() => {
      expect(screen.getByText('Confirm as Real Risk')).toBeInTheDocument();
    });

    // Mock successful fetch
    (globalThis.fetch as any).mockResolvedValueOnce({ ok: true });

    // Click confirm
    fireEvent.click(screen.getByText('Confirm as Real Risk'));

    // Verify it posts
    expect(globalThis.fetch).toHaveBeenCalledWith(expect.stringContaining('/confirm-risk'), expect.any(Object));

    // Verify button changes to Confirmed and BOTH buttons are disabled
    await waitFor(() => {
      expect(screen.getByText('Confirmed')).toBeInTheDocument();
    });

    const confirmBtn = screen.getByText('Confirmed');
    const rejectBtn = screen.getByText('Reject as False Alarm');

    expect(confirmBtn).toBeDisabled();
    expect(rejectBtn).toBeDisabled();
  });

  it('handles simulation commands correctly', async () => {
    let wsInstance: MockWebSocket;
    globalThis.WebSocket = class extends MockWebSocket {
      constructor(_url: string) {
        super(_url);
        wsInstance = this;
      }
    } as any;

    render(<Dashboard />);
    await waitFor(() => expect(wsInstance).toBeDefined());
    
    act(() => {
      wsInstance!.onmessage({ data: JSON.stringify({
        state: { is_paused: false, sensors: [], active_permits: [] },
        analysis: { risk_detected: false, risk_level: 'none', reason: 'Nominal' },
        recent_actions: []
      })});
    });

    await waitFor(() => {
      expect(screen.getByText('Simulation Controls')).toBeInTheDocument();
    });

    (globalThis.fetch as any).mockResolvedValue({ ok: true });

    // Click Pause
    fireEvent.click(screen.getByText('⏸ Pause'));
    expect(globalThis.fetch).toHaveBeenCalledWith(expect.stringContaining('/api/simulation/pause'), { method: 'POST' });

    // Click Inject Leak
    fireEvent.click(screen.getByText('⚠️ Inject Gas Leak (H2S Spike)'));
    expect(globalThis.fetch).toHaveBeenCalledWith(expect.stringContaining('/api/simulation/inject/leak'), { method: 'POST' });
  });
});
