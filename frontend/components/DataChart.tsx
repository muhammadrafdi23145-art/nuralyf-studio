"use client";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

interface DataChartProps {
  data: Record<string, any>[];
}

export default function DataChart({ data }: DataChartProps) {
  if (!data || data.length < 2) return null;

  const keys = Object.keys(data[0]);
  const numericKey = keys.find(
    (k) => typeof data[0][k] === "number" && !Number.isNaN(data[0][k])
  );
  const labelKey = keys.find((k) => k !== numericKey);

  if (!numericKey || !labelKey) return null;

  // Batasi maksimal 15 baris agar grafik tetap terbaca rapi
  const chartData = data.slice(0, 15).map((row) => ({
    label: String(row[labelKey] ?? "-").slice(0, 20),
    value: Number(row[numericKey]),
  }));

  return (
    <div className="mt-3 mb-2 rounded-xl border border-slate-700/80 bg-slate-900/70 p-4">
      <div className="mb-2 flex items-center justify-between text-xs text-slate-400">
        <span className="font-medium text-slate-200">
          Visualisasi Otomatis: {numericKey} per {labelKey}
        </span>
        <span>{chartData.length} data ditampilkan</span>
      </div>
      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 8, right: 12, left: 0, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
            <XAxis
              dataKey="label"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              angle={-20}
              textAnchor="end"
              interval={0}
            />
            <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                border: "1px solid #334155",
                borderRadius: "8px",
                fontSize: "12px",
                color: "#f8fafc",
              }}
            />
            <Bar dataKey="value" name={numericKey} fill="#3b82f6" radius={[6, 6, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}