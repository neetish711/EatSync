"use client";

import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { signIn } from "next-auth/react";
import {
  RecaptchaVerifier,
  signInWithPhoneNumber,
  ConfirmationResult,
} from "firebase/auth";
import { auth } from "@/lib/firebase";

// ────────────────────────────────────────────────────────────────────────────
// Types
// ────────────────────────────────────────────────────────────────────────────
type Step = "phone" | "otp";

// ────────────────────────────────────────────────────────────────────────────
// Helpers
// ────────────────────────────────────────────────────────────────────────────
function formatIndianPhone(raw: string): string {
  const digits = raw.replace(/\D/g, "");
  if (digits.startsWith("91") && digits.length === 12) return `+${digits}`;
  if (digits.length === 10) return `+91${digits}`;
  if (digits.startsWith("+")) return raw.trim();
  return `+${digits}`;
}

// ────────────────────────────────────────────────────────────────────────────
// Component
// ────────────────────────────────────────────────────────────────────────────
export default function LoginPage() {
  const router = useRouter();

  // Form state
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState(["", "", "", "", "", ""]);
  const [step, setStep] = useState<Step>("phone");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resendCountdown, setResendCountdown] = useState(0);

  // Firebase confirmation result
  const confirmationRef = useRef<ConfirmationResult | null>(null);
  const recaptchaContainerRef = useRef<HTMLDivElement>(null);
  const otpInputsRef = useRef<(HTMLInputElement | null)[]>([]);

  // ── Countdown timer for resend ──────────────────────────────────────────
  useEffect(() => {
    if (resendCountdown <= 0) return;
    const id = setInterval(() => setResendCountdown((c) => c - 1), 1000);
    return () => clearInterval(id);
  }, [resendCountdown]);

  // ── Auto-focus first OTP box when switching to OTP step ─────────────────
  useEffect(() => {
    if (step === "otp") {
      setTimeout(() => otpInputsRef.current[0]?.focus(), 100);
    }
  }, [step]);

  // ── Step 1: Send OTP ────────────────────────────────────────────────────
  async function handleSendOtp(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);

    const formattedPhone = formatIndianPhone(phone);
    if (!/^\+\d{10,15}$/.test(formattedPhone)) {
      setError("Please enter a valid phone number.");
      setLoading(false);
      return;
    }

    try {
      // Initialise invisible reCAPTCHA (required by Firebase phone auth)
      if (!recaptchaContainerRef.current) throw new Error("reCAPTCHA container missing");

      const recaptchaVerifier = new RecaptchaVerifier(
        auth,
        recaptchaContainerRef.current,
        { size: "invisible" }
      );

      const confirmation = await signInWithPhoneNumber(
        auth,
        formattedPhone,
        recaptchaVerifier
      );
      confirmationRef.current = confirmation;
      setStep("otp");
      setResendCountdown(60);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to send OTP";
      setError(friendlyFirebaseError(msg));
    } finally {
      setLoading(false);
    }
  }

  // ── Step 2: Verify OTP ──────────────────────────────────────────────────
  async function handleVerifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);

    const otpCode = otp.join("");
    if (otpCode.length !== 6) {
      setError("Please enter the full 6-digit OTP.");
      setLoading(false);
      return;
    }

    try {
      if (!confirmationRef.current) throw new Error("Session expired. Please resend OTP.");

      // Verify with Firebase
      const credential = await confirmationRef.current.confirm(otpCode);
      const firebaseToken = await credential.user.getIdToken();

      // Exchange Firebase token for EatSync session
      const result = await signIn("credentials", {
        firebaseToken,
        redirect: false,
      });

      if (result?.error) {
        throw new Error("Authentication failed. Please try again.");
      }

      router.push("/dashboard");
      router.refresh();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "OTP verification failed";
      setError(friendlyFirebaseError(msg));
    } finally {
      setLoading(false);
    }
  }

  // ── Resend OTP ──────────────────────────────────────────────────────────
  async function handleResend() {
    if (resendCountdown > 0) return;
    setOtp(["", "", "", "", "", ""]);
    setStep("phone");
    confirmationRef.current = null;
  }

  // ── OTP box key handling ─────────────────────────────────────────────────
  function handleOtpChange(index: number, value: string) {
    const digit = value.replace(/\D/g, "").slice(-1);
    const newOtp = [...otp];
    newOtp[index] = digit;
    setOtp(newOtp);
    if (digit && index < 5) {
      otpInputsRef.current[index + 1]?.focus();
    }
  }

  function handleOtpKeyDown(index: number, e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Backspace" && !otp[index] && index > 0) {
      otpInputsRef.current[index - 1]?.focus();
    }
  }

  function handleOtpPaste(e: React.ClipboardEvent<HTMLInputElement>) {
    const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    if (pasted.length === 6) {
      e.preventDefault();
      setOtp(pasted.split(""));
      otpInputsRef.current[5]?.focus();
    }
  }

  // ────────────────────────────────────────────────────────────────────────
  // Render
  // ────────────────────────────────────────────────────────────────────────
  return (
    <div className="min-h-screen es-auth-bg flex items-center justify-center p-4">
      {/* Invisible reCAPTCHA mount point */}
      <div ref={recaptchaContainerRef} />

      <div className="w-full max-w-md">
        {/* Card */}
        <div className="bg-white rounded-2xl shadow-xl p-8 space-y-6">
          {/* Logo */}
          <div className="text-center space-y-1">
            <div className="text-4xl">🥗</div>
            <h1 className="text-2xl font-bold text-primary-800">EatSync</h1>
            <p className="text-sm text-neutral-500">Health that keeps up with your life</p>
          </div>

          {/* Step indicator */}
          <div className="flex items-center gap-2">
            <StepDot active={step === "phone"} done={step === "otp"} label="1" />
            <div className="flex-1 h-0.5 bg-neutral-200">
              <div
                className="h-full bg-primary-600 transition-all duration-300"
                style={{ width: step === "otp" ? "100%" : "0%" }}
              />
            </div>
            <StepDot active={step === "otp"} done={false} label="2" />
          </div>

          {/* Error banner */}
          {error && (
            <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700 flex items-start gap-2">
              <span className="mt-0.5">⚠️</span>
              <span>{error}</span>
            </div>
          )}

          {/* ── Phone step ── */}
          {step === "phone" && (
            <form onSubmit={handleSendOtp} className="space-y-4">
              <div>
                <label
                  htmlFor="phone"
                  className="block text-sm font-medium text-neutral-700 mb-1.5"
                >
                  Mobile number
                </label>
                <div className="flex items-center border border-neutral-300 rounded-lg focus-within:ring-2 focus-within:ring-primary-500 focus-within:border-primary-500 overflow-hidden transition">
                  <span className="px-3 py-2.5 bg-neutral-50 border-r border-neutral-300 text-sm text-neutral-600 select-none">
                    🇮🇳 +91
                  </span>
                  <input
                    id="phone"
                    type="tel"
                    inputMode="numeric"
                    autoComplete="tel"
                    placeholder="98765 43210"
                    value={phone}
                    onChange={(e) => {
                      setError(null);
                      setPhone(e.target.value);
                    }}
                    disabled={loading}
                    className="flex-1 px-3 py-2.5 text-sm outline-none bg-white disabled:bg-neutral-50 disabled:text-neutral-400"
                    required
                  />
                </div>
                <p className="mt-1.5 text-xs text-neutral-400">
                  We&apos;ll send you a one-time password via SMS
                </p>
              </div>

              <button
                type="submit"
                disabled={loading || phone.replace(/\D/g, "").length < 10}
                className="w-full py-2.5 px-4 rounded-lg bg-primary-800 text-white text-sm font-semibold
                  hover:bg-primary-700 active:bg-primary-900 transition-colors
                  disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? (
                  <span className="flex items-center justify-center gap-2">
                    <Spinner /> Sending OTP…
                  </span>
                ) : (
                  "Get OTP →"
                )}
              </button>
            </form>
          )}

          {/* ── OTP step ── */}
          {step === "otp" && (
            <form onSubmit={handleVerifyOtp} className="space-y-5">
              <div>
                <p className="text-sm text-neutral-600 mb-3">
                  Enter the 6-digit code sent to{" "}
                  <span className="font-semibold text-neutral-800">
                    {formatIndianPhone(phone)}
                  </span>
                </p>

                {/* OTP boxes */}
                <div className="flex gap-2 justify-between">
                  {otp.map((digit, i) => (
                    <input
                      key={i}
                      ref={(el) => {
                        otpInputsRef.current[i] = el;
                      }}
                      type="text"
                      inputMode="numeric"
                      maxLength={1}
                      value={digit}
                      onChange={(e) => handleOtpChange(i, e.target.value)}
                      onKeyDown={(e) => handleOtpKeyDown(i, e)}
                      onPaste={i === 0 ? handleOtpPaste : undefined}
                      disabled={loading}
                      className="w-11 h-12 text-center text-lg font-semibold border border-neutral-300 rounded-lg
                        focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none
                        transition disabled:opacity-50 bg-white"
                    />
                  ))}
                </div>
              </div>

              <button
                type="submit"
                disabled={loading || otp.join("").length !== 6}
                className="w-full py-2.5 px-4 rounded-lg bg-primary-800 text-white text-sm font-semibold
                  hover:bg-primary-700 active:bg-primary-900 transition-colors
                  disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? (
                  <span className="flex items-center justify-center gap-2">
                    <Spinner /> Verifying…
                  </span>
                ) : (
                  "Verify & Sign in"
                )}
              </button>

              {/* Resend */}
              <div className="text-center text-sm">
                {resendCountdown > 0 ? (
                  <span className="text-neutral-400">
                    Resend OTP in {resendCountdown}s
                  </span>
                ) : (
                  <button
                    type="button"
                    onClick={handleResend}
                    className="text-primary-700 hover:underline font-medium"
                  >
                    Resend OTP
                  </button>
                )}
              </div>

              <button
                type="button"
                onClick={() => {
                  setStep("phone");
                  setError(null);
                  confirmationRef.current = null;
                }}
                className="w-full text-sm text-neutral-500 hover:text-neutral-700 transition"
              >
                ← Change number
              </button>
            </form>
          )}
        </div>

        <p className="mt-6 text-center text-xs text-neutral-400">
          By signing in you agree to our Terms of Service and Privacy Policy.
        </p>
      </div>
    </div>
  );
}

// ────────────────────────────────────────────────────────────────────────────
// Sub-components
// ────────────────────────────────────────────────────────────────────────────
function StepDot({
  active,
  done,
  label,
}: {
  active: boolean;
  done: boolean;
  label: string;
}) {
  return (
    <div
      className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shrink-0 transition-colors ${
        done
          ? "bg-primary-600 text-white"
          : active
          ? "bg-primary-800 text-white ring-2 ring-primary-300"
          : "bg-neutral-200 text-neutral-500"
      }`}
    >
      {done ? "✓" : label}
    </div>
  );
}

function Spinner() {
  return (
    <svg
      className="animate-spin h-4 w-4 text-white"
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
      />
    </svg>
  );
}

// ────────────────────────────────────────────────────────────────────────────
// Firebase error → human message
// ────────────────────────────────────────────────────────────────────────────
function friendlyFirebaseError(msg: string): string {
  if (msg.includes("invalid-phone-number")) return "Invalid phone number format.";
  if (msg.includes("too-many-requests")) return "Too many attempts. Please try again later.";
  if (msg.includes("invalid-verification-code")) return "Incorrect OTP. Please try again.";
  if (msg.includes("code-expired")) return "OTP has expired. Please resend.";
  if (msg.includes("quota-exceeded")) return "SMS quota exceeded. Contact support.";
  if (msg.includes("network-request-failed")) return "Network error. Check your connection.";
  return msg.replace(/Firebase: /gi, "").replace(/\s*\(auth\/.*\)/, "");
}
