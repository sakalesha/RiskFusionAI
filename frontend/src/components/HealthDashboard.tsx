import { useEffect, useState } from "react";
import { Activity, Server, Clock, Cpu, Zap, Database } from "lucide-react";
import { API_URL } from "../config";

interface Metrics {
  latency: {
    feature_engineering_ms: number;
    cep_ms: number;
    anomaly_detection_ms: number;
    fact_assertion_ms: number;
    parallel_rules_and_retrieval_ms: number;
    decision_engine_ms: number;
    total_tick_ms: number;
  };
  throughput: number;
}

export default function HealthDashboard() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const res = await fetch(`${API_URL}/metrics`);
        if (!res.ok) throw new Error("Failed to fetch");
        const data = await res.json();
        setMetrics(data);
      } catch (err) {
        console.error("Failed to fetch metrics", err);
      }
    };
    
    fetchMetrics();
    const interval = setInterval(fetchMetrics, 2000);
    return () => clearInterval(interval);
  }, []);

  if (!metrics) {
    return (
      <div className="flex items-center justify-center h-full text-white/50 min-h-screen">
        <Activity className="animate-pulse mr-2" /> Loading System Telemetry...
      </div>
    );
  }

  const { latency, throughput } = metrics;

  return (
    <div className="p-8 space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-light text-white tracking-wide">System Health</h1>
          <p className="text-emerald-400 text-sm font-medium mt-1">Core Engine Telemetry Active</p>
        </div>
        <div className="flex items-center space-x-2 px-4 py-2 rounded-full bg-emerald-500/10 border border-emerald-500/20">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-emerald-400 text-sm font-semibold">ONLINE</span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        
        {/* Total Latency Card */}
        <div className="bg-white/5 border border-white/10 rounded-2xl p-6 backdrop-blur-xl shadow-2xl relative overflow-hidden group hover:border-emerald-500/30 transition-all duration-300">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
            <Clock size={64} />
          </div>
          <h3 className="text-white/60 text-sm font-medium mb-1">Tick Budget Latency</h3>
          <div className="flex items-baseline space-x-2">
            <span className="text-4xl font-light text-white">{latency.total_tick_ms}</span>
            <span className="text-white/40">ms</span>
          </div>
          <div className="mt-4 h-1 w-full bg-white/5 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-emerald-500 to-cyan-500 transition-all duration-500"
              style={{ width: `${Math.min((latency.total_tick_ms / 100) * 100, 100)}%` }}
            />
          </div>
        </div>

        {/* Throughput Card */}
        <div className="bg-white/5 border border-white/10 rounded-2xl p-6 backdrop-blur-xl shadow-2xl relative overflow-hidden group hover:border-blue-500/30 transition-all duration-300">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
            <Activity size={64} />
          </div>
          <h3 className="text-white/60 text-sm font-medium mb-1">Pipeline Throughput</h3>
          <div className="flex items-baseline space-x-2">
            <span className="text-4xl font-light text-white">{throughput}</span>
            <span className="text-white/40">ticks/window</span>
          </div>
        </div>

        {/* Inference Card */}
        <div className="bg-white/5 border border-white/10 rounded-2xl p-6 backdrop-blur-xl shadow-2xl relative overflow-hidden group hover:border-purple-500/30 transition-all duration-300">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
            <Cpu size={64} />
          </div>
          <h3 className="text-white/60 text-sm font-medium mb-1">Vector DB Latency</h3>
          <div className="flex items-baseline space-x-2">
            <span className="text-4xl font-light text-white">{latency.parallel_rules_and_retrieval_ms}</span>
            <span className="text-white/40">ms</span>
          </div>
        </div>

      </div>

      <h2 className="text-xl font-light text-white mt-12 mb-4 tracking-wide border-b border-white/10 pb-2">Pipeline Breakdown</h2>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Feature Eng", value: latency.feature_engineering_ms, icon: Zap, color: "text-yellow-400" },
          { label: "CEP Engine", value: latency.cep_ms, icon: Activity, color: "text-blue-400" },
          { label: "Anomaly Detection", value: latency.anomaly_detection_ms, icon: Server, color: "text-rose-400" },
          { label: "Fact Assertion", value: latency.fact_assertion_ms, icon: Database, color: "text-emerald-400" },
        ].map((stage, idx) => (
          <div key={idx} className="bg-white/5 border border-white/5 rounded-xl p-4 flex items-center justify-between hover:bg-white/10 transition-colors">
            <div className="flex items-center space-x-3">
              <stage.icon size={20} className={stage.color} />
              <span className="text-white/80 font-medium text-sm">{stage.label}</span>
            </div>
            <span className="text-white font-mono text-sm">{stage.value}ms</span>
          </div>
        ))}
      </div>
    </div>
  );
}
