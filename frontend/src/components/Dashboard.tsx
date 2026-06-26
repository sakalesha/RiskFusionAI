import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle, Activity, Users } from "lucide-react";
import MapComponent from "./MapComponent";

interface SensorData {
  id: string;
  type: string;
  zone: string;
  value: number;
  unit: string;
  threshold: number;
}

interface PermitData {
  id: string;
  type: string;
  zone: string;
  status: string;
  workers: number;
}

export default function Dashboard() {
  const [data, setData] = useState<any>(null);
  const [connectionStatus, setConnectionStatus] = useState("Connecting...");

  useEffect(() => {
    // Connect to our FastAPI WebSocket
    const ws = new WebSocket("ws://localhost:8000/ws");

    ws.onopen = () => {
      setConnectionStatus("Connected - Live Data");
    };

    ws.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      setData(payload);
    };

    ws.onclose = () => {
      setConnectionStatus("Disconnected");
    };

    return () => {
      ws.close();
    };
  }, []);

  if (!data) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-slate-950 text-white">
        <div className="text-xl animate-pulse text-cyan-400">Loading RiskFusion Intelligence Engine...</div>
      </div>
    );
  }

  const { state, analysis, recent_actions } = data;
  const isRiskDetected = analysis?.risk_detected;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6 font-sans">
      <header className="flex justify-between items-center mb-8 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
            RiskFusion AI
          </h1>
          <p className="text-slate-400 mt-1">Industrial Safety Intelligence</p>
        </div>
        <div className="flex items-center gap-3 bg-slate-900 px-4 py-2 rounded-full border border-slate-800 shadow-inner">
          <div className={`w-3 h-3 rounded-full ${connectionStatus.includes('Connected') ? 'bg-emerald-400 animate-pulse' : 'bg-red-500'}`}></div>
          <span className="text-sm text-slate-300 font-medium">{connectionStatus}</span>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: AI Analysis & Actions */}
        <div className="flex flex-col gap-6">
          <div className={`p-6 rounded-2xl border backdrop-blur-sm transition-all duration-500 ${isRiskDetected ? 'bg-rose-950/40 border-rose-800/50 shadow-[0_0_30px_rgba(225,29,72,0.15)]' : 'bg-emerald-950/20 border-emerald-900/50'}`}>
            <div className="flex items-center gap-3 mb-4">
              {isRiskDetected ? <AlertTriangle className="text-rose-500 w-6 h-6" /> : <CheckCircle className="text-emerald-500 w-6 h-6" />}
              <h2 className="text-xl font-semibold">AI Risk Analysis</h2>
            </div>
            <div className="space-y-4">
              <div>
                <p className="text-sm text-slate-400 uppercase tracking-wider mb-1">Status</p>
                <p className={`text-lg font-medium ${isRiskDetected ? 'text-rose-400' : 'text-emerald-400'}`}>
                  {isRiskDetected ? `RISK LEVEL: ${analysis?.risk_level?.toUpperCase()}` : "ALL SYSTEMS NOMINAL"}
                </p>
              </div>
              <div className="p-4 bg-slate-900/50 rounded-xl border border-slate-800">
                <p className="text-sm text-slate-300 leading-relaxed">{analysis?.reason}</p>
              </div>
              {isRiskDetected && analysis?.recommended_action && (
                <div className="mt-4 p-4 bg-rose-500/10 border border-rose-500/20 rounded-xl">
                  <p className="text-sm font-semibold text-rose-400 mb-1">RECOMMENDED ACTION:</p>
                  <p className="text-slate-200">{analysis.recommended_action}</p>
                </div>
              )}
            </div>
          </div>

          <div className="bg-slate-900/40 border border-slate-800/50 p-6 rounded-2xl flex-1">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Activity className="w-5 h-5 text-blue-400" />
              Live Sensor Telemetry
            </h2>
            <div className="space-y-3">
              {state.sensors?.map((sensor: SensorData) => (
                <div key={sensor.id} className="flex justify-between items-center p-3 bg-slate-800/30 rounded-lg">
                  <div>
                    <p className="text-sm font-medium text-slate-200">{sensor.type.replace('gas_', '').toUpperCase()} Gas</p>
                    <p className="text-xs text-slate-500">{sensor.zone}</p>
                  </div>
                  <div className="text-right">
                    <p className={`font-mono font-bold ${sensor.value > sensor.threshold * 0.8 ? 'text-amber-400' : 'text-emerald-400'}`}>
                      {sensor.value.toFixed(2)} {sensor.unit}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Geospatial Map */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          <div className="bg-slate-900/40 border border-slate-800/50 rounded-2xl overflow-hidden h-[500px] relative shadow-2xl">
             <MapComponent state={state} isRiskDetected={isRiskDetected} />
             <div className="absolute top-4 left-4 bg-slate-950/80 backdrop-blur-md p-3 rounded-xl border border-slate-700 z-[1000]">
                <h3 className="text-sm font-semibold mb-2">Active Work Permits</h3>
                {state.active_permits?.map((permit: PermitData) => (
                  <div key={permit.id} className="flex items-center gap-2 text-xs text-slate-300 mb-1">
                    <Users className="w-3 h-3 text-cyan-400" />
                    <span>{permit.type} ({permit.workers} workers) - {permit.zone}</span>
                  </div>
                ))}
             </div>
          </div>

          {/* Action Log */}
          <div className="bg-slate-900/40 border border-slate-800/50 p-6 rounded-2xl">
            <h2 className="text-lg font-semibold mb-4">Orchestrator Action Log</h2>
            <div className="space-y-2 max-h-40 overflow-y-auto pr-2 custom-scrollbar">
              {recent_actions && recent_actions.length > 0 ? (
                recent_actions.map((action: any) => (
                  <div key={action.id} className="flex items-start gap-3 p-3 bg-slate-800/30 rounded-lg border-l-2 border-amber-500">
                    <div className="text-xs text-slate-500 mt-0.5">{new Date(action.timestamp * 1000).toLocaleTimeString()}</div>
                    <div>
                      <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-400 mb-1 inline-block">
                        {action.type}
                      </span>
                      <p className="text-sm text-slate-300">{action.description}</p>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-slate-500 text-sm italic">No emergency actions triggered recently.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
