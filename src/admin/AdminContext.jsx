import { createContext, useContext, useEffect, useState } from 'react';
import { adminApi } from '../lib/api.js';
const AdminContext = createContext(null);
const SESSION_CHECK_TIMEOUT_MS = 12000;

async function checkAdminSession(token, controller) {
  const timeoutId = setTimeout(() => controller.abort(), SESSION_CHECK_TIMEOUT_MS);
  try {
    return await adminApi.me(token, controller.signal);
  } catch (error) {
    if (controller.signal.aborted) {
      throw new Error('Pemeriksaan sesi admin melewati batas waktu. Periksa koneksi backend, lalu coba lagi.');
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}

export function AdminProvider({ children }) {
  const [token,setToken]=useState(()=>sessionStorage.getItem('portfolio_admin_token')||'');
  const [user,setUser]=useState(null);
  const [checking,setChecking]=useState(true);
  const [sessionError,setSessionError]=useState('');
  const [retryCount,setRetryCount]=useState(0);

  useEffect(()=>{
    let alive=true;
    if(!token){
      setUser(null);
      setSessionError('');
      setChecking(false);
      return;
    }

    const controller=new AbortController();
    setChecking(true);
    setSessionError('');
    (async()=>{
      try{
        const me=await checkAdminSession(token,controller);
        if(alive)setUser(me);
      }catch(error){
        if(!alive)return;
        if(error.status===401){
          sessionStorage.removeItem('portfolio_admin_token');
          setToken('');
          setUser(null);
        }else{
          setSessionError(error.message||'Sesi admin tidak dapat diperiksa. Coba lagi.');
        }
      }finally{
        if(alive)setChecking(false);
      }
    })();

    return()=>{
      alive=false;
      controller.abort();
    };
  },[token,retryCount]);

  const login=async(credentials)=>{
    const result=await adminApi.login(credentials);
    const me=await checkAdminSession(result.access_token,new AbortController());
    sessionStorage.setItem('portfolio_admin_token',result.access_token);
    setToken(result.access_token);
    setUser(me);
    setSessionError('');
    return me;
  };
  const logout=()=>{sessionStorage.removeItem('portfolio_admin_token');setToken('');setUser(null);setSessionError('');};
  const retrySession=()=>{setChecking(true);setSessionError('');setRetryCount(count=>count+1);};
  return <AdminContext.Provider value={{token,user,checking,sessionError,login,logout,retrySession}}>{children}</AdminContext.Provider>;
}
export function useAdmin(){return useContext(AdminContext)}
