import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle, Activity, Users, ShieldX, ServerCrash, Settings } from "lucide-react";
import MapComponent from "./MapComponent";
import type { DashboardPayload, SensorData, PermitData } from "../types";
import { logger } from "../utils/logger";

export default function Dashboard() {
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [connectionStatus, setConnectionStatus] = useState("Connecting...");
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [isStale, setIsStale] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [rejecting, setRejecting] = useState(false);
  const [actionTaken, setActionTaken] = useState<'confirmed' | 'rejected' | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  // A5: Reconnection logic with backoff
  useEffect(() => {
    let ws: WebSocket;
    let reconnectTimeout: ReturnType<typeof setTimeout>;
    let retryCount = 0;
    
    const connect = () => {
      ws = new WebSocket("ws://localhost:8000/ws");
      
      ws.onopen = () => {
        setConnectionStatus("Connected - Live Data");
        retryCount = 0;
        setIsStale(false);
      };
      
      ws.onmessage = (event) => {
        const payload = JSON.parse(event.data);
        setData(payload);
        setLastUpdated(new Date());
        setIsStale(false);
        logger.interaction("WebSocket Payload Received");
        // Reset feedback state for new analysis reasons
        setActionTaken(null);
        setSubmitError(null);
      };
      
      ws.onclose = () => {
        const backoff = Math.min(1000 * Math.pow(1.5, retryCount), 10000);
        setConnectionStatus(`Disconnected - Reconnecting in ${Math.round(backoff/1000)}s...`);
        logger.warn("WebSocket Disconnected", { retryCount, backoff });
        retryCount++;
        reconnectTimeout = setTimeout(connect, backoff);
      };
      
      ws.onerror = (e) => {
          logger.error("WebSocket Error", e);
          ws.close();
      };
    };
    
    connect();
    
    return () => {
      clearTimeout(reconnectTimeout);
      if (ws) ws.close();
    };
  }, []);

  // Staleness check
  useEffect(() => {
    const interval = setInterval(() => {
      if (lastUpdated && (new Date().getTime() - lastUpdated.getTime() > 10000)) {
        setIsStale(true);
        setConnectionStatus("Stale Data - Connection Lost");
      }
    }, 2000);
    return () => clearInterval(interval);
  }, [lastUpdated]);

  const handleConfirmRisk = async () => {
    if (!data?.analysis || !data?.state) return;
    setConfirming(true);
    setSubmitError(null);
    try {
      const res = await fetch("http://localhost:8000/confirm-risk", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          decision: data.analysis,
          facts: data.state.sensors.map((s: SensorData) => ({ entity: s.zone, attribute: s.type, value: s.value })),
          confirmed: true
        })
      });
      if (!res.ok) throw new Error(`Server returned ${res.status}`);
      logger.interaction("Operator Action", { action: "Confirm Risk" });
      setActionTaken('confirmed');
    } catch (e) {
      setSubmitError('Failed to record confirmation — please retry or notify engineering.');
      logger.error("Failed to confirm risk", e);
    } finally {
      setConfirming(false);
    }
  };

  const handleRejectRisk = async () => {
    if (!data?.analysis || !data?.state) return;
    setRejecting(true);
    setSubmitError(null);
    try {
      const res = await fetch("http://localhost:8000/reject-risk", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          decision: data.analysis,
          facts: data.state.sensors.map((s: SensorData) => ({ entity: s.zone, attribute: s.type, value: s.value })),
          confirmed: false
        })
      });
      if (!res.ok) throw new Error(`Server returned ${res.status}`);
      logger.interaction("Operator Action", { action: "Reject Risk" });
      setActionTaken('rejected');
    } catch (e) {
      setSubmitError('Failed to record rejection — please retry or notify engineering.');
      logger.error("Failed to reject risk", e);
    } finally {
      setRejecting(false);
    }
  };

  const handleResolveAction = async (actionId: string) => {
    try {
      await fetch("http://localhost:8000/resolve-action", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action_id: actionId })
      });
      logger.interaction("Operator Action", { action: "Resolve Orchestrator Event", actionId });
    } catch (e) {
      logger.error("Failed to resolve action", e, { actionId });
    }
  };

  const handleSimCommand = async (command: string) => {
    try {
      await fetch(`http://localhost:8000/api/simulation/${command}`, { method: "POST" });
      logger.interaction("Simulation Command", { command });
    } catch (e) {
      logger.error(`Failed to send simulation command: ${command}`, e);
    }
  };

  if (!data && !isStale) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-slate-950 text-white">
        <div className="text-xl animate-pulse text-cyan-400">Loading RiskFusion Intelligence Engine...</div>
      </div>
    );
  }

  const state = data?.state;
  const analysis = data?.analysis;
  const recent_actions = data?.recent_actions || [];
  
  const isRiskDetected = analysis?.risk_detected;
  
  // A4: Distinguish Rule vs Pure Anomaly
  const isPureAnomaly = isRiskDetected && (!analysis?.rule_trace || analysis.rule_trace.length === 0);
  
  // A6 & A7: Visual redundancy and styling
  const riskLevel = analysis?.risk_level?.toLowerCase() || 'none';
  let BannerIcon = CheckCircle;
  let bannerColor = 'bg-emerald-950/20 border-emerald-900/50';
  let iconColor = 'text-emerald-500';
  let title = "ALL SYSTEMS NOMINAL";
  
  if (isStale) {
      BannerIcon = ServerCrash;
      bannerColor = 'bg-slate-900/80 border-slate-700';
      iconColor = 'text-slate-400';
      title = "CONNECTION LOST - STALE DATA";
  } else if (isRiskDetected) {
      if (riskLevel === 'critical') {
          BannerIcon = ShieldX;
          bannerColor = 'bg-rose-950/40 border-rose-800/50 shadow-[0_0_30px_rgba(225,29,72,0.15)]';
          iconColor = 'text-rose-500';
          title = "CRITICAL RISK DETECTED";
      } else if (riskLevel === 'medium') {
          BannerIcon = AlertTriangle;
          bannerColor = 'bg-amber-950/30 border-amber-800/50 shadow-[0_0_20px_rgba(245,158,11,0.15)]';
          iconColor = 'text-amber-500';
          title = "MEDIUM RISK DETECTED";
      }
      
      if (isPureAnomaly) {
          title = "STATISTICAL ANOMALY FLAGGED";
      }
  }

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
          <div className={`w-3 h-3 rounded-full ${(!isStale && connectionStatus.includes('Live')) ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'}`}></div>
          <span className="text-sm text-slate-300 font-medium">{connectionStatus}</span>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: AI Analysis & Actions */}
        <div className="flex flex-col gap-6">
          <div className={`p-6 rounded-2xl border backdrop-blur-sm transition-all duration-500 ${bannerColor}`}>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                <BannerIcon className={`${iconColor} w-6 h-6`} />
                <h2 className={`text-xl font-semibold ${isStale ? 'text-slate-400' : ''}`}>{title}</h2>
              </div>
              
              {/* A1: Confidence Display */}
              {!isStale && isRiskDetected && analysis?.confidence !== undefined && (
                <div className="flex items-center gap-2">
                  <span className="text-xs uppercase tracking-wider text-slate-400">Confidence</span>
                  <div className="bg-slate-900 border border-slate-700 rounded-full px-3 py-1 flex items-center gap-2">
                    <div className="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                      <div 
                        className={`h-full ${analysis.confidence >= 0.8 ? 'bg-emerald-500' : 'bg-amber-500'}`} 
                        style={{ width: `${analysis.confidence * 100}%` }}
                      />
                    </div>
                    <span className="text-sm font-mono font-bold text-white">{(analysis.confidence * 100).toFixed(0)}%</span>
                  </div>
                </div>
              )}
            </div>
            
            <div className="space-y-4">
              <div className="p-4 bg-slate-900/50 rounded-xl border border-slate-800">
                {/* A7: Aggregate Reason */}
                <p className="text-sm text-slate-300 leading-relaxed">{isStale ? "Cannot determine safety state. Check connectivity." : analysis?.reason || "Awaiting data..."}</p>
                {/* Surface 1-hop Precautionary Alerts */}
                {!isStale && analysis?.adjacent_warnings && analysis.adjacent_warnings.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-slate-700/50 flex flex-col gap-1">
                    {analysis.adjacent_warnings.map((w, idx) => (
                      <p key={idx} className="text-xs text-amber-400 font-medium tracking-wide">
                        Adjacent Warning: {w.zone} at {w.level.toUpperCase()} level.
                      </p>
                    ))}
                  </div>
                )}
              </div>
              
              {!isStale && isRiskDetected && analysis?.recommended_action && (
                <div className={`mt-4 p-4 rounded-xl border ${riskLevel === 'critical' ? 'bg-rose-500/10 border-rose-500/20' : 'bg-amber-500/10 border-amber-500/20'}`}>
                  <p className={`text-sm font-semibold mb-1 ${riskLevel === 'critical' ? 'text-rose-400' : 'text-amber-400'}`}>RECOMMENDED ACTION:</p>
                  <p className="text-slate-200">{analysis.recommended_action}</p>
                </div>
              )}
              
              {/* Operator Feedback Loop */}
              {!isStale && isPureAnomaly && (
                <div className="mt-4 flex flex-col items-end gap-2">
                  <div className="flex justify-end gap-3 w-full">
                    <button 
                      onClick={handleRejectRisk}
                      disabled={rejecting || actionTaken !== null}
                      className="flex-1 bg-slate-800 hover:bg-slate-700 border border-slate-600 text-white px-4 py-2 rounded-lg text-sm font-semibold transition-colors disabled:opacity-50"
                    >
                      {rejecting ? "Logging..." : (actionTaken === 'rejected' ? "Rejected" : "Reject as False Alarm")}
                    </button>
                    <button 
                      onClick={handleConfirmRisk}
                      disabled={confirming || actionTaken !== null}
                      className="flex-1 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-lg text-sm font-semibold transition-colors disabled:opacity-50"
                    >
                      {confirming ? "Logging..." : (actionTaken === 'confirmed' ? "Confirmed" : "Confirm as Real Risk")}
                    </button>
                  </div>
                  {submitError && <p className="text-xs font-semibold text-rose-400 text-right">{submitError}</p>}
                </div>
              )}
              
              {!isStale && isRiskDetected && analysis && (
                <details className="mt-4 group bg-slate-900/50 rounded-xl border border-slate-700 overflow-hidden">
                  <summary className="p-3 cursor-pointer text-sm font-semibold text-slate-300 hover:text-white hover:bg-slate-800 transition-colors">
                    <span>Evidence & Trace Data</span>
                  </summary>
                  <div className="p-4 border-t border-slate-700 bg-slate-950/50 space-y-4">
                    {/* B1: Defensive logic for rules */}
                    <div>
                      <h4 className="text-xs text-slate-400 uppercase tracking-wider mb-2">Rules Fired</h4>
                      {analysis?.rule_trace && analysis.rule_trace.length > 0 ? (
                        <div className="space-y-2">
                          {analysis.rule_trace.map((rule: any, i: number) => (
                            <div key={i} className="bg-slate-900 border border-slate-800 p-2 rounded text-xs text-slate-300">
                              <span className="text-rose-400 font-bold mr-2">{rule.rule_id}</span>
                              {rule.description}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-slate-500 italic">No hardcoded rules fired.</p>
                      )}
                    </div>
                    
                    {/* B2: Defensive logic for precedents */}
                    <div>
                      <h4 className="text-xs text-slate-400 uppercase tracking-wider mb-2">Retrieved Context</h4>
                      {analysis?.retrieved_precedents && analysis.retrieved_precedents.length > 0 ? (
                        <div className="space-y-2">
                          {analysis.retrieved_precedents.map((doc: any, i: number) => (
                            <div key={i} className="bg-slate-900 border border-slate-800 p-2 rounded text-xs text-slate-300 flex flex-col gap-1">
                              <div>
                                <span className="text-cyan-400 font-bold mr-2">{doc.doc_id}</span>
                                <span className="text-slate-500 uppercase tracking-wider text-[10px] mr-2">[{doc.type}]</span>
                              </div>
                              <span className="text-slate-400">{doc.content}</span>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-slate-500 italic">No related historical incidents found.</p>
                      )}
                    </div>
                  </div>
                </details>
              )}
            </div>
          </div>

          <div className="bg-slate-900/40 border border-slate-800/50 p-6 rounded-2xl flex-1">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Activity className="w-5 h-5 text-blue-400" />
              Live Sensor Telemetry
            </h2>
            <div className="space-y-3">
              {state?.sensors?.map((sensor: SensorData) => (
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
          
          <div className="bg-slate-900/40 border border-slate-800/50 p-6 rounded-2xl flex-1 mt-6">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Settings className="w-5 h-5 text-indigo-400" />
              Simulation Controls
            </h2>
            <div className="flex flex-col gap-3">
               <div className="flex gap-2">
                  <button onClick={() => state?.is_paused ? handleSimCommand('resume') : handleSimCommand('pause')} 
                          className="flex-1 bg-slate-800 hover:bg-slate-700 text-white px-3 py-2 rounded border border-slate-700 text-sm font-semibold transition-colors">
                    {state?.is_paused ? "▶ Resume" : "⏸ Pause"}
                  </button>
                  <button onClick={() => handleSimCommand('reset')} 
                          className="flex-1 bg-slate-800 hover:bg-slate-700 text-white px-3 py-2 rounded border border-slate-700 text-sm font-semibold transition-colors">
                    🔄 Reset Nominal
                  </button>
               </div>
               <button onClick={() => handleSimCommand('inject/leak')} 
                       className="bg-amber-900/50 hover:bg-amber-800/50 border border-amber-700 text-amber-100 px-3 py-2 rounded text-sm font-semibold transition-colors text-left flex items-center gap-2">
                 ⚠️ Inject Gas Leak (H2S Spike)
               </button>
               <button onClick={() => handleSimCommand('inject/permit')} 
                       className="bg-rose-900/50 hover:bg-rose-800/50 border border-rose-700 text-rose-100 px-3 py-2 rounded text-sm font-semibold transition-colors text-left flex items-center gap-2">
                 🔥 Inject Permit Violation (Zone C)
               </button>
            </div>
          </div>
        </div>

        {/* Right Column: Geospatial Map */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          <div className="bg-slate-900/40 border border-slate-800/50 rounded-2xl overflow-hidden h-[500px] relative shadow-2xl">
             {state && <MapComponent state={state} isRiskDetected={isRiskDetected} />}
             <div className="absolute top-4 left-4 bg-slate-950/80 backdrop-blur-md p-3 rounded-xl border border-slate-700 z-[1000]">
                <h3 className="text-sm font-semibold mb-2">Active Work Permits</h3>
                {state?.active_permits?.map((permit: PermitData) => (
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
                recent_actions.map((action: any) => {
                  // A2: HUMAN_REVIEW distinctive styling
                  const isHumanReview = action.type === 'HUMAN_REVIEW';
                  const isResolved = action.status === 'resolved';
                  return (
                    <div key={action.id} className={`flex items-start gap-3 p-3 rounded-lg border-l-2 ${isHumanReview && !isResolved ? 'bg-amber-900/30 border-amber-500' : 'bg-slate-800/30 border-slate-500'}`}>
                      <div className="text-xs text-slate-500 mt-0.5">{new Date(action.timestamp * 1000).toLocaleTimeString()}</div>
                      <div className="flex-1">
                        <span className={`text-xs font-bold px-2 py-0.5 rounded-full mb-1 inline-block ${isHumanReview && !isResolved ? 'bg-amber-500 text-slate-900' : 'bg-slate-700 text-slate-300'}`}>
                          {action.type}
                        </span>
                        {isHumanReview && !isResolved && <span className="ml-2 text-xs font-bold text-amber-400 tracking-wide">AWAITING OPERATOR ACTION</span>}
                        {isResolved && <span className="ml-2 text-xs font-bold text-emerald-400 tracking-wide">RESOLVED</span>}
                        <p className={`text-sm ${isHumanReview && !isResolved ? 'text-amber-100' : 'text-slate-300'}`}>{action.description}</p>
                      </div>
                      {!isResolved && (action.status === 'pending_review' || action.status === 'unacknowledged') && (
                        <button 
                          onClick={() => handleResolveAction(action.id)}
                          className="bg-emerald-600 hover:bg-emerald-500 text-white px-3 py-1 rounded text-xs font-semibold transition-colors shrink-0"
                        >
                          Resolve
                        </button>
                      )}
                    </div>
                  );
                })
              ) : (
                <p className="text-slate-500 text-sm italic">No emergency actions triggered recently.</p>
              )}
            </div>
          </div>
          
          {/* B3: Performance timing footprint */}
          <div className="text-right text-[10px] text-slate-600 font-mono">
            {lastUpdated && `Last tick processed at: ${lastUpdated.toISOString()}`}
          </div>
        </div>
      </div>
    </div>
  );
}
