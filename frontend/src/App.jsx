import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Landing from './pages/Landing';
import SearchMain from './pages/SearchMain';
import Search from './pages/Search';
import SearchResult from './pages/SearchResult';
import Login from './pages/Login';
import CaseDetail from './pages/CaseDetail';
import CaseCompare from './pages/CaseCompare';
import CaseIrac from './pages/CaseIrac';
import CaseStorage from './pages/CaseStorage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/guide" element={<SearchMain />} />
        <Route path="/search" element={<Search />} />
        <Route path="/result" element={<SearchResult />} />
        <Route path="/login" element={<Login />} />
        <Route path="/detail" element={<CaseDetail />} />
        <Route path="/compare" element={<CaseCompare />} />
        <Route path="/irac" element={<CaseIrac />} />
        <Route path="/storage" element={<CaseStorage />} />
      </Routes>
    </BrowserRouter>
  );
}

