import { useState } from "react";
import { Helmet } from "react-helmet-async";
import { GoogleLogin, CredentialResponse } from '@react-oauth/google';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { authApi } from '@/services/authService';
import { AuthFormField } from "@/components/AuthFormField";
import { SpeakeeLogo } from "@/components/SpeakeeLogo";
import { useLogin } from "@/hooks/useLogin";
import { useRegister } from "@/hooks/useRegister";

export default function AuthPage() {
  const [activeTab, setActiveTab] = useState<"login" | "register" | "reset">("login");
  const { mutate: login, isPending: isLoggingIn, error: loginError } = useLogin();
  const { mutate: registerMutate, isPending: isRegistering, error: registerError } = useRegister();
  const navigate = useNavigate();
  const authContext = useAuth();

  const handleSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (activeTab === "login") {
      const email = (document.getElementById("login-email") as HTMLInputElement)?.value?.trim();
      const password = (document.getElementById("login-password") as HTMLInputElement)?.value;
      if (!email || !password) return;
      login({ email, password });
      return;
    }
    if (activeTab === "register") {
      const email = (document.getElementById("register-email") as HTMLInputElement)?.value?.trim();
      const password = (document.getElementById("register-password") as HTMLInputElement)?.value;
      const confirm = (document.getElementById("register-confirm-password") as HTMLInputElement)?.value;
      if (!email || !password) return;
      if (password !== confirm) {
        alert("Mật khẩu xác nhận không khớp");
        return;
      }
      registerMutate({ email, password });
      return;
    }
    // TODO: reset password flow
  };

  const handleGoogleSuccess = async (credentialResponse: CredentialResponse) => {
    try {
      if (!credentialResponse.credential) {
        console.error('No credential received from Google');
        return;
      }
      await authApi.googleLogin(credentialResponse.credential);
      // Refetch user data and redirect
      await authContext.refetch();
      navigate('/');
    } catch (error: any) {
      console.error('Google login failed', error);
      alert(error?.response?.data?.data || 'Google login failed. Please try again.');
    }
  };

  const handleGoogleError = () => {
    console.error('Google login failed');
    alert('Google login failed. Please try again.');
  };

  return (
    <>
      <Helmet>
        <title>Login or Register - Speakee</title>
        <meta name="description" content="Log in or create a new account on Speakee - English AI Learning Platform." />
      </Helmet>

      {/* Nền sáng */}
      <div className="flex flex-col items-center justify-center min-h-screen px-4 py-8 bg-gray-100">
        {/* Logo */}
        <SpeakeeLogo variant="orange" />

        {/* Card Container - Nền trắng */}
        <div className="w-full max-w-md overflow-hidden bg-white shadow-lg rounded-2xl">
          {/* Tabs Header */}
          <div className="flex border-b border-gray-200">
            <button
              onClick={() => setActiveTab("login")}
              className={`flex-1 py-4 px-6 text-sm font-medium transition-all duration-300 relative ${activeTab === "login"
                  ? "text-primary-600"
                  : "text-gray-500 hover:text-gray-800"
                }`}
            >
              Login
              {activeTab === "login" && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary-500" />
              )}
            </button>
            <button
              onClick={() => setActiveTab("register")}
              className={`flex-1 py-4 px-6 text-sm font-medium transition-all duration-300 relative ${activeTab === "register"
                  ? "text-primary-600"
                  : "text-gray-500 hover:text-gray-800"
                }`}
            >
              Register
              {activeTab === "register" && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary-500" />
              )}
            </button>
            <button
              onClick={() => setActiveTab("reset")}
              className={`flex-1 py-4 px-6 text-sm font-medium transition-all duration-300 relative ${activeTab === "reset"
                  ? "text-primary-600"
                  : "text-gray-500 hover:text-gray-800"
                }`}
            >
              Reset
              {activeTab === "reset" && (
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary-500" />
              )}
            </button>
          </div>

          {/* Tabs Content */}
          <div className="p-8">
            {/* Login Form */}
            {activeTab === "login" && (
              <form onSubmit={handleSubmit} className="space-y-6">
                <AuthFormField
                  label="Email"
                  id="login-email"
                  type="email"
                  autoComplete="email"
                />
                <AuthFormField
                  label="Password"
                  id="login-password"
                  type="password"
                  autoComplete="current-password"
                />
                <div className="space-y-3">
                  <button
                    type="submit"
                    disabled={isLoggingIn}
                    className="w-full px-4 py-3 font-medium text-white transition-all duration-300 rounded-lg bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2"
                  >
                    {isLoggingIn ? "Signing in..." : "Sign In"}
                  </button>
                  {loginError && (
                    <p className="text-sm text-center text-red-500">
                      {"detail" in (loginError as any) ? (loginError as any).detail : "Đăng nhập thất bại"}
                    </p>
                  )}
                  <div className="flex items-center justify-center gap-2 text-xs text-gray-500">
                    <span className="leading-relaxed">
                      Everyone's safety and security comes first
                    </span>
                    <span className="text-gray-400">•</span>
                    <button
                      type="button"
                      onClick={() => setActiveTab("reset")}
                      className="underline transition-colors duration-200 text-primary-600 hover:text-primary-700 underline-offset-2"
                    >
                      Forgot password?
                    </button>
                  </div>
                </div>

                {/* Google Sign-In */}
                <div className="relative my-6">
                  <div className="absolute inset-0 flex items-center">
                    <div className="w-full border-t border-gray-300"></div>
                  </div>
                  <div className="relative flex justify-center text-sm">
                    <span className="px-2 text-gray-500 bg-white">Or continue with</span>
                  </div>
                </div>

                <div className="flex justify-center">
                  <GoogleLogin
                    onSuccess={handleGoogleSuccess}
                    onError={handleGoogleError}
                    theme="outline"
                    size="large"
                    width="100%"
                  />
                </div>
              </form>
            )}

            {/* Register Form */}
            {activeTab === "register" && (
              <form onSubmit={handleSubmit} className="space-y-5">
                <AuthFormField
                  label="Email"
                  id="register-email"
                  type="email"
                  autoComplete="email"
                />
                <AuthFormField
                  label="Password"
                  id="register-password"
                  type="password"
                  autoComplete="new-password"
                />
                <AuthFormField
                  label="Confirm Password"
                  id="register-confirm-password"
                  type="password"
                  autoComplete="new-password"
                />
                <div className="space-y-3">
                  <button
                    type="submit"
                    disabled={isRegistering}
                    className="w-full px-4 py-3 font-medium text-white transition-all duration-300 rounded-lg bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2"
                  >
                    {isRegistering ? "Creating..." : "Create Account"}
                  </button>
                  {registerError && (
                    <p className="text-sm text-center text-red-500">
                      {"response" in (registerError as any) ? (registerError as any).response?.data?.data ?? "Đăng ký thất bại" : "Đăng ký thất bại"}
                    </p>
                  )}
                  <p className="text-xs leading-relaxed text-center text-gray-500">
                    Everyone's safety and security comes first
                  </p>
                </div>
              </form>
            )}

            {/* Reset Password Form */}
            {activeTab === "reset" && (
              <form onSubmit={handleSubmit} className="space-y-6" id="reset-password">
                <div className="mb-6 text-center">
                  <h3 className="mb-2 text-xl font-semibold text-gray-800">Reset Password</h3>
                  <p className="text-sm text-gray-500">Enter your email to receive a password reset link</p>
                </div>
                <AuthFormField
                  label="Email"
                  id="reset-email"
                  type="email"
                  autoComplete="email"
                />
                <div className="space-y-3">
                  <button
                    type="submit"
                    className="w-full px-4 py-3 font-medium text-white transition-all duration-300 rounded-lg bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2"
                  >
                    Send Reset Link
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveTab("login")}
                    className="w-full text-sm text-gray-500 transition-colors duration-200 hover:text-gray-700"
                  >
                    ← Back to Login
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      </div>
    </>
  );
}