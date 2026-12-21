import { useLocation, useNavigate } from 'react-router-dom';
import logoIcon from '../assets/logo-icon.png';
import './Navbar.css';

const SEARCH_PATHS = ['/', '/search', '/result', '/detail'];

export default function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();

  const isSearchActive = SEARCH_PATHS.includes(location.pathname);
  const isCompareActive = location.pathname === '/compare';
  const isIracActive = location.pathname === '/irac';
  const isStorageActive = location.pathname === '/storage';

  const accessToken = localStorage.getItem('access_token');
  const userName = localStorage.getItem('user_name');

  const handleLogout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_name');
    navigate('/');
  };

  return (
    <nav className="navbar">
      <div className="navbar-logo" onClick={() => navigate('/')}>
        <img src={logoIcon} alt="" className="navbar-logo-icon" />
        <span className="navbar-logo-text">
          <span className="navbar-logo-law">Law-</span>
          <span className="navbar-logo-sight">Sight</span>
        </span>
      </div>
      <ul className="navbar-menu">
        <li className={isSearchActive ? 'active' : ''} onClick={() => navigate('/search')}>판례 검색</li>
        <li className={isCompareActive ? 'active' : ''} onClick={() => navigate('/compare')}>판례 비교 분석</li>
        <li className={isIracActive ? 'active' : ''} onClick={() => navigate('/irac')}>IRAC 전략 리포트</li>
        <li className={isStorageActive ? 'active' : ''} onClick={() => navigate('/storage')}>보관함</li>
      </ul>
      {accessToken ? (
        <div className="navbar-user">
          <span className="navbar-user-name">{userName}님</span>
          <button className="navbar-login" onClick={handleLogout}>로그아웃</button>
        </div>
      ) : (
        <button className="navbar-login" onClick={() => navigate('/login')}>로그인</button>
      )}
    </nav>
  );
}
