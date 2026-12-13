import "./veriagent-theme.css";
import { ThemeController } from "./ThemeController";
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <><ThemeController /><App /></>
  </React.StrictMode>
);
