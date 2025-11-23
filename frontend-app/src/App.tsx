import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ApprovalDashboard } from './components/ApprovalDashboard';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<ApprovalDashboard />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
