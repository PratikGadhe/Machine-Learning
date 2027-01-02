import { Route, Routes } from 'react-router'

import Layout from './components/Layout.jsx'
import Compare from './pages/Compare.jsx'
import Dashboard from './pages/Dashboard.jsx'
import History from './pages/History.jsx'
import ModelInfo from './pages/ModelInfo.jsx'
import NotFound from './pages/NotFound.jsx'
import Predict from './pages/Predict.jsx'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="predict" element={<Predict />} />
        <Route path="compare" element={<Compare />} />
        <Route path="history" element={<History />} />
        <Route path="model" element={<ModelInfo />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
