import { cacheGet, cacheSet } from "./idb";

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  cacheKey?: string
): Promise<T> {
  try {
    const res = await fetch(path, options);
    const isJson = res.headers.get("content-type")?.includes("application/json");
    const data = isJson ? await res.json() : null;
    if (!res.ok) {
      throw new Error(data?.detail || data?.message || `Request failed (${res.status})`);
    }
    if (cacheKey && options.method === undefined) {
      await cacheSet(cacheKey, data);
    }
    return data as T;
  } catch (err) {
    if (cacheKey) {
      const cached = await cacheGet<T>(cacheKey);
      if (cached) return cached;
    }
    throw err;
  }
}

export interface StreamCallbacks {
  onStart?: (info: { conversation_id: string; citations?: unknown[] }) => void;
  onMeta?: (info: { provider: string; model: string }) => void;
  onToken?: (text: string) => void;
  onError?: (message: string) => void;
  onDone?: (info: { message_id: string | null; provider: string; model: string; error: boolean }) => void;
}

export async function streamChat(
  body: Record<string, unknown>,
  callbacks: StreamCallbacks,
  signal?: AbortSignal
): Promise<void> {
  const res = await fetch("/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok || !res.body) {
    const errText = await res.text().catch(() => "");
    callbacks.onError?.(errText || `Chat stream failed (${res.status})`);
    return;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";
    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data:")) continue;
      try {
        const evt = JSON.parse(line.slice(5).trim());
        if (evt.type === "start") callbacks.onStart?.(evt);
        else if (evt.type === "meta") callbacks.onMeta?.(evt);
        else if (evt.type === "token") callbacks.onToken?.(evt.text);
        else if (evt.type === "error") callbacks.onError?.(evt.message);
        else if (evt.type === "done") callbacks.onDone?.(evt);
      } catch {
        // Skip malformed event chunk
      }
    }
  }
}

export async function compressImageToBlob(
  fileOrCanvas: File | Blob | HTMLCanvasElement,
  maxDimension = 1024,
  quality = 0.78
): Promise<Blob> {
  if (fileOrCanvas instanceof HTMLCanvasElement) {
    return new Promise<Blob>((resolve, reject) => {
      fileOrCanvas.toBlob(
        (b) => (b ? resolve(b) : reject(new Error("Canvas compression failed."))),
        "image/jpeg",
        quality
      );
    });
  }
  const imgUrl = URL.createObjectURL(fileOrCanvas);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error("Failed to read image."));
      el.src = imgUrl;
    });
    let { width, height } = img;
    if (Math.max(width, height) > maxDimension) {
      const scale = maxDimension / Math.max(width, height);
      width = Math.round(width * scale);
      height = Math.round(height * scale);
    }
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Canvas unavailable.");
    ctx.drawImage(img, 0, 0, width, height);
    return await new Promise<Blob>((resolve, reject) => {
      canvas.toBlob(
        (b) => (b ? resolve(b) : reject(new Error("Image encode failed."))),
        "image/jpeg",
        quality
      );
    });
  } finally {
    URL.revokeObjectURL(imgUrl);
  }
}
