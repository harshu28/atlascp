export default function StatCard({ title, value, max, icon: Icon, color = 'blue' }) {
  const pct = max ? Math.round((value / max) * 100) : null
  const colors = {
    blue:   'bg-blue-50 text-blue-600',
    green:  'bg-green-50 text-green-600',
    purple: 'bg-purple-50 text-purple-600',
    orange: 'bg-orange-50 text-orange-600',
    red:    'bg-red-50 text-red-600',
  }
  return (
    <div className="card p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-medium text-gray-500">{title}</span>
        {Icon && (
          <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${colors[color]}`}>
            <Icon size={18} />
          </div>
        )}
      </div>
      <div className="text-2xl font-bold text-gray-900">
        {value}{max != null && <span className="text-sm font-normal text-gray-400"> / {max}</span>}
      </div>
      {pct != null && (
        <div className="mt-3">
          <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
            <div className="h-full bg-atlas-500 rounded-full transition-all" style={{ width: `${Math.min(pct, 100)}%` }} />
          </div>
          <span className="text-xs text-gray-400 mt-1 block">{pct}% used</span>
        </div>
      )}
    </div>
  )
}
