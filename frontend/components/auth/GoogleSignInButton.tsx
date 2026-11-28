"use client";

import Script from "next/script";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { authApi } from "@/lib/api/auth";
import { getErrorMessage } from "@/lib/api/errors";
import { useSignIn } from "./useSignIn";

/** Client ID của Google (FR-AUTH-003). Để trống thì không hiện nút. */
const CLIENT_ID = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID ?? "";

interface GoogleId {
  initialize(options: { client_id: string; callback: (response: { credential: string }) => void; ux_mode?: string }): void;
  renderButton(element: HTMLElement, options: Record<string, string | number>): void;
}
declare global {
  interface Window {
    google?: { accounts: { id: GoogleId } };
  }
}

/**
 * Nút "Tiếp tục với Google" dùng Google Identity Services: Google trả về ID token (JWT do Google ký),
 * frontend gửi token cho backend /auth/google; backend kiểm tra chữ ký, hạn dùng và đúng Client ID
 * rồi đăng nhập hoặc tạo tài khoản mới. Mật khẩu Google không bao giờ đi qua hệ thống.
 */
export function GoogleSignInButton() {
  const signIn = useSignIn();
  const box = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const google = window.google?.accounts.id;
    if (!ready || !google || !box.current) return;
    google.initialize({
      client_id: CLIENT_ID,
      callback: async ({ credential }) => {
        try {
          signIn(await authApi.google(credential));
        } catch (error) {
          toast.error(getErrorMessage(error));
        }
      },
    });
    google.renderButton(box.current, { theme: "outline", size: "large", text: "continue_with", locale: "vi", width: 320 });
  }, [ready, signIn]);

  if (!CLIENT_ID) return null;

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3 text-xs text-muted-foreground">
        <span className="h-px flex-1 bg-border" /> hoặc <span className="h-px flex-1 bg-border" />
      </div>
      <Script src="https://accounts.google.com/gsi/client" strategy="afterInteractive" onReady={() => setReady(true)} />
      <div ref={box} className="flex justify-center" data-testid="google-signin" />
    </div>
  );
}
