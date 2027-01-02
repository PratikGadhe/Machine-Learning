import { api } from '../api/client.js'
import { Async, Card, PageHeader } from '../components/ui.jsx'
import { formatClockTime, formatNumber, formatWh } from '../format.js'
import { useApi } from '../hooks/useApi.js'

const ALGORITHMS = [
  ['Linear Regression', 'Fits one weighted sum of the features.'],
  ['Ridge Regression', 'Linear, with a penalty that shrinks large weights.'],
  ['Lasso Regression', 'Linear, with a penalty that can set weights to zero.'],
  ['Elastic Net', 'Linear, mixing the Ridge and Lasso penalties.'],
  ['KNN', 'Averages the most similar past moments.'],
  ['Support Vector Regression', 'Fits a curve that ignores small errors, using a kernel.'],
  ['Decision Tree', 'Splits the data with yes or no questions and predicts from each group.'],
  ['Random Forest', 'Averages many trees built on random samples.'],
  ['Gradient Boosting', 'Adds small trees one at a time, each correcting the errors so far.'],
]

function Facts({ items }) {
  return (
    <dl className="grid gap-3 text-sm sm:grid-cols-2">
      {items.map(([term, value]) => (
        <div key={term} className="min-w-0">
          <dt className="text-slate-500">{term}</dt>
          <dd className="font-medium break-words">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

function Selected({ data }) {
  const { model, training, input_rules: rules, loaded } = data
  return (
    <>
      {!loaded && (
        <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-800">
          The selected model cannot be loaded, so forecasts are unavailable.
        </p>
      )}
      <Card title={`Selected model: ${model.name}`}>
        <Facts
          items={[
            ['Version', model.version],
            ['Validation MAE / RMSE', `${formatWh(model.validation.mae)} / ${formatWh(model.validation.rmse)}`],
            ['Validation R²', model.validation.r2.toFixed(3)],
            ['Test MAE / RMSE', `${formatWh(model.test.mae)} / ${formatWh(model.test.rmse)}`],
            ['Test R²', model.test.r2.toFixed(3)],
            ['Settings', Object.entries(model.hyperparameters ?? {}).map(([k, v]) => `${k}: ${v}`).join(', ') || 'Defaults'],
          ]}
        />
        <p className="mt-4 text-sm text-slate-600">
          Selection rule: models within one standard error of the best validation RMSE count as
          tied. Among those with a comparably low MAE, the simplest is chosen.
        </p>
      </Card>
      <Card title="Inputs">
        <p className="text-sm">
          {rules.readings} previous readings in {rules.unit}, {rules.order}, and the target time.
          Each reading must be between {rules.minimum_wh} and {rules.maximum_wh}. The model learned
          from readings between {rules.observed_minimum_wh} and {rules.observed_maximum_wh}.
        </p>
        <p className="mt-2 text-sm">Features computed from them: {training.feature_names.join(', ')}.</p>
      </Card>
      <Card title="Training">
        <Facts
          items={[
            ['Dataset', training.dataset_name],
            ['Trained on', `${formatClockTime(training.train_start)} to ${formatClockTime(training.train_end)}`],
            ['Tested on', `${formatClockTime(training.test_start)} to ${formatClockTime(training.test_end)}`],
            ['Interval', `${formatNumber(rules.interval_minutes)} minutes`],
            ['Libraries', Object.entries(training.library_versions).map(([k, v]) => `${k} ${v}`).join(', ')],
            ['Dataset checksum (SHA-256)', training.dataset_sha256],
          ]}
        />
      </Card>
    </>
  )
}

export default function ModelInfo() {
  const selected = useApi(api.selectedModel)
  return (
    <>
      <PageHeader title="Model information">
        What makes the forecasts, and where it falls short.
      </PageHeader>
      <Async result={selected}>{(data) => <Selected data={data} />}</Async>
      <Card title="Limitations">
        <ul className="list-disc space-y-1 pl-5 text-sm">
          <li>Sudden spikes are hard to foresee and are often under-forecast.</li>
          <li>The data covers one house for about four and a half months of 2016.</li>
          <li>It forecasts appliance energy only, not lights or total household electricity.</li>
          <li>This is an educational demonstration, not advice about another home.</li>
        </ul>
      </Card>
      <Card title="Algorithms compared">
        <dl className="space-y-2 text-sm">
          {ALGORITHMS.map(([name, text]) => (
            <div key={name}>
              <dt className="font-medium">{name}</dt>
              <dd className="text-slate-600">{text}</dd>
            </div>
          ))}
        </dl>
      </Card>
    </>
  )
}
