import { Routes, Route } from 'react-router-dom'
import { Layout } from './components/Layout'
import Dashboard from './pages/Dashboard'
import Explorer from './pages/Explorer'
import PlayerDetail from './pages/PlayerDetail'
import Simulator from './pages/Simulator'
import ModelLab from './pages/ModelLab'
import Ops from './pages/Ops'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/explorer" element={<Explorer />} />
        <Route path="/player/:playerId" element={<PlayerDetail />} />
        <Route path="/simulator" element={<Simulator />} />
        <Route path="/model-lab" element={<ModelLab />} />
        <Route path="/ops" element={<Ops />} />
      </Routes>
    </Layout>
  )
}
