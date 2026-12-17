/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import express from "express";
import path from "path";
import dotenv from "dotenv";
import { createServer as createViteServer } from "vite";
import { createProxyMiddleware } from "http-proxy-middleware";

dotenv.config();

const app = express();
const PORT = 3000;
const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

// Proxy all /api/* requests to the FastAPI backend (strips /api prefix).
// Mounted BEFORE express.json() — otherwise the JSON body parser would
// consume the request stream and the proxy would forward an empty body,
// hanging POST requests like /api/chatbot/ask indefinitely.
app.use(
  "/api",
  createProxyMiddleware({
    target: BACKEND_URL,
    changeOrigin: true,
    pathRewrite: { "^/api": "" },
    on: {
      error: (err, req, res: any) => {
        console.error("[proxy error]", err.message);
        res.status(502).json({ error: "Backend FastAPI non disponible. Lancez: uvicorn main:app --port 8000" });
      },
    },
  })
);

app.use(express.json({ limit: "25mb" }));

// Vite Middleware integration for development and static serving in production
async function startServer() {
  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`[DocIntelligence Server] running on http://0.0.0.0:${PORT}`);
    console.log(`[Proxy] /api → ${BACKEND_URL}`);
  });
}

startServer();
