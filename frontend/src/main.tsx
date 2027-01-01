import "@fontsource/literata/latin-400.css";
import "@fontsource/literata/latin-500.css";
import "@fontsource/literata/latin-700.css";
import "@fontsource/literata/latin-ext-400.css";
import "@fontsource/literata/latin-ext-500.css";
import "@fontsource/literata/latin-ext-700.css";
import "./style.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { App } from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
);
