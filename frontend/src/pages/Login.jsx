import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { loginWithGoogleCode } from '../api/authApi';
import './Login.css';

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID;
const GIS_SCRIPT_SRC = 'https://accounts.google.com/gsi/client';

export default function Login() {
  const navigate = useNavigate();
  const [status, setStatus] = useState('idle'); // 'idle' | 'loading' | 'error'
  const [errorMessage, setErrorMessage] = useState('');
  const [sdkReady, setSdkReady] = useState(!!window.google?.accounts?.oauth2);

  useEffect(() => {
    if (sdkReady) return;

    const existing = document.querySelector(`script[src="${GIS_SCRIPT_SRC}"]`);
    const script = existing || document.createElement('script');

    const handleLoad = () => setSdkReady(true);
    const handleError = () => {
      console.error('구글 로그인 SDK 로드 실패');
      setErrorMessage('구글 로그인을 불러오지 못했습니다. 네트워크 상태를 확인해주세요.');
      setStatus('error');
    };

    script.addEventListener('load', handleLoad);
    script.addEventListener('error', handleError);

    if (!existing) {
      script.src = GIS_SCRIPT_SRC;
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    } else if (window.google?.accounts?.oauth2) {
      queueMicrotask(() => setSdkReady(true));
    }

    return () => {
      script.removeEventListener('load', handleLoad);
      script.removeEventListener('error', handleError);
    };
  }, [sdkReady]);

  const handleGoogleLogin = () => {
    if (!sdkReady || !window.google?.accounts?.oauth2) {
      setErrorMessage('구글 로그인을 아직 불러오는 중입니다. 잠시 후 다시 시도해주세요.');
      setStatus('error');
      return;
    }

    const client = window.google.accounts.oauth2.initCodeClient({
      client_id: GOOGLE_CLIENT_ID,
      scope: 'openid email profile',
      ux_mode: 'popup',
      callback: async (response) => {
        if (response.error) {
          console.error('구글 인증 실패:', response.error);
          setErrorMessage('구글 로그인에 실패했습니다.');
          setStatus('error');
          return;
        }

        setStatus('loading');
        try {
          const user = await loginWithGoogleCode(response.code);
          localStorage.setItem('access_token', user.access_token);
          localStorage.setItem('user_name', user.name);
          navigate('/');
        } catch (err) {
          console.error('로그인 요청 실패:', err);
          setErrorMessage('로그인 서버에 연결할 수 없습니다.');
          setStatus('error');
        }
      },
    });

    client.requestCode();
  };

  return (
    <div className="login-page">
      <Navbar />
      <div className="login-container">
        <div className="login-card">
          <h1 className="login-title">로그인</h1>
          <p className="login-subtitle">Google 계정으로 로그인하여 서비스를 이용하세요.</p>

          <button className="btn-google" onClick={handleGoogleLogin} disabled={!sdkReady || status === 'loading'}>
            <svg className="google-icon" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
              <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
              <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" fill="#FBBC05"/>
              <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
            </svg>
            {status === 'loading' ? '로그인 중...' : !sdkReady ? '불러오는 중...' : 'Google 계정으로 로그인'}
          </button>

          {status === 'error' && <p className="login-error">{errorMessage}</p>}
        </div>
      </div>

      <Footer />
    </div>
  );
}
