
import React, { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import "bootstrap/dist/css/bootstrap.min.css";
import "../styles/Login.css";
import loginpic from "../assets/loginn.jpg";
import { useAuth } from "../context/AuthContext";

import { verifyOTP } from "../api/api";

const Login = () => {
  const navigate = useNavigate();
  const { login, completeLogin, user, loading } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [showOtp, setShowOtp] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!loading && user) {
      navigate("/profile");
    }
  }, [user, loading, navigate]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      if (showOtp) {
        // Verify OTP
        const res = await verifyOTP(email, otp);
        await completeLogin(res.access || res.access_token, res.refresh || res.refresh_token);
        navigate("/profile");
      } else {
        // Login Request
        const res = await login(email, password);
        if (res && res.otp_required) {
          setShowOtp(true);
          setMessage(res.detail || "Please enter the OTP sent to your email.");
        } else {
          navigate("/profile");
        }
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Authentication failed. Please check your inputs.");
    }
  };

  return (
    <div
      className="login-container"
      style={{
        backgroundImage: `url(${loginpic})`,
      }}
    >
      {/* Form Box */}
      <div className="login-form-box">
        <h2
          style={{
            marginBottom: "30px",
            fontWeight: "700",
            color: "#6a0202e2",
          }}
        >
          Start your journey!
        </h2>

        <form onSubmit={handleSubmit}>
          {!showOtp ? (
            <>
              <div className="mb-3 text-start" style={{ color: "#000000" }}>
                <label htmlFor="email" className="form-label fw-semibold">
                  Email address
                </label>
                <input
                  type="email"
                  className="form-control shadow-sm"
                  id="email"
                  placeholder="Enter your email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>

              <div className="mb-3 text-start" style={{ color: "#000000" }}>
                <label htmlFor="password" className="form-label fw-semibold">
                  Password
                </label>
                <input
                  type="password"
                  className="form-control shadow-sm"
                  id="password"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
              </div>
            </>
          ) : (
            <div className="mb-3 text-start" style={{ color: "#000000" }}>
              <label htmlFor="otp" className="form-label fw-semibold">
                OTP Code
              </label>
              <input
                type="text"
                className="form-control shadow-sm"
                id="otp"
                placeholder="Enter 6-digit OTP"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                required
              />
            </div>
          )}

          {message && <div style={{ color: "green", marginBottom: "10px", textAlign: "left" }}>{message}</div>}
          {error && <div style={{ color: "red", marginBottom: "10px", textAlign: "left" }}>{error}</div>}

          <button
            type="submit"
            style={{
              backgroundColor: "#6a0202e2",
              color: "#fff",
              fontWeight: "600",
              padding: "10px",
              width: "100%",
              borderRadius: "10px",
              marginTop: "15px",
            }}
            onMouseOver={(e) =>
              (e.target.style.backgroundColor = "#000000")
            }
            onMouseOut={(e) =>
              (e.target.style.backgroundColor = "#6a0202e2")
            }
          >
            Login
          </button>
        </form>

        <p style={{ marginTop: "20px", color: "#555" }}>
          Don't have an account?{" "}
          <Link to="/choose-role" style={{ color: "#6c63ff" }}>
            Sign Up
          </Link>
        </p>
      </div>
    </div>
  );
};

export default Login;