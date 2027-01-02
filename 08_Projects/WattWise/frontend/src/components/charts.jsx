import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { formatNumber } from '../format.js'

const axis = { stroke: 'var(--axis)', tick: { fontSize: 12 }, tickLine: false }
const legendText = (value) => <span className="text-slate-700">{value}</span>
const tooltip = { formatter: (value) => formatNumber(value), itemStyle: { color: '#0f172a' } }

function Frame({ label, height, children }) {
  return (
    <div role="img" aria-label={label} style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        {children}
      </ResponsiveContainer>
    </div>
  )
}

export function TrendChart({ data, x, y, name, label }) {
  return (
    <Frame label={label} height={260}>
      <LineChart data={data} margin={{ left: -12, right: 8 }}>
        <CartesianGrid stroke="var(--grid)" vertical={false} />
        <XAxis dataKey={x} {...axis} minTickGap={32} />
        <YAxis {...axis} />
        <Tooltip {...tooltip} />
        <Line dataKey={y} name={name} stroke="var(--series-1)" strokeWidth={2} dot={false} isAnimationActive={false} />
      </LineChart>
    </Frame>
  )
}

export function ColumnChart({ data, x, y, name, label }) {
  return (
    <Frame label={label} height={260}>
      <BarChart data={data} margin={{ left: -12, right: 8 }}>
        <CartesianGrid stroke="var(--grid)" vertical={false} />
        <XAxis dataKey={x} {...axis} />
        <YAxis {...axis} />
        <Tooltip {...tooltip} cursor={{ fill: '#f1f5f9' }} />
        <Bar dataKey={y} name={name} fill="var(--series-1)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
      </BarChart>
    </Frame>
  )
}

/** Validation and test values of one metric, one pair of bars per model. */
export function MetricChart({ data, label }) {
  return (
    <Frame label={label} height={data.length * 34 + 60}>
      <BarChart data={data} layout="vertical" margin={{ right: 16 }} barGap={2}>
        <CartesianGrid stroke="var(--grid)" horizontal={false} />
        <XAxis type="number" {...axis} />
        <YAxis type="category" dataKey="name" width={122} {...axis} interval={0} />
        <Tooltip {...tooltip} cursor={{ fill: '#f1f5f9' }} />
        <Legend formatter={legendText} itemSorter={null} />
        <Bar dataKey="validation" name="Validation" fill="var(--series-1)" radius={[0, 4, 4, 0]} isAnimationActive={false} />
        <Bar dataKey="test" name="Test" fill="var(--series-2)" radius={[0, 4, 4, 0]} isAnimationActive={false} />
      </BarChart>
    </Frame>
  )
}
