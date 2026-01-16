# PDF Editor - React Frontend

基於 Vite + TypeScript + React 的高效能 PDF 編輯工具專案基礎。

## 🚀 快速開始

### 1. 安裝環境
確保您的環境已安裝 Node.js (建議 v18+)。

```bash
npm install
```

### 2. 開發模式
啟動 Vite 開發伺服器。

```bash
npm run dev
```

### 3. 構建與生產預覽
```bash
# 構建專案
npm run build

# 預覽構建產物
npm run preview
```

### 4. 代碼規範檢查與格式化
```bash
# Lint 檢查
npm run lint

# Prettier 格式化
npm run format
```

## 🛠 專案結構
- `.github/workflows/`: CI/CD 定義 (GitHub Actions)。
- `src/`: 原始碼目錄。
  - `main.tsx`: 入口文件。
  - `App.tsx`: 根組件。
  - `index.css`: 全域樣式。
- `index.html`: 入口 HTML。
- `vite.config.ts`: Vite 配置。
- `tsconfig.json`: TypeScript 配置。
- `.eslintrc.cjs`: ESLint 配置。
- `.prettierrc`: Prettier 配置。

## 📦 部署說明
本專案已配置 GitHub Actions。當代碼推送至 `main` 分支時，會自動執行檢查、構建，並部署至 GitHub Pages。

**注意：** 如果是部署到 `<username>.github.io/<repo>/`，請在 `vite.config.ts` 中加入 `base: '/<repo>/'`。

## 🛡 關鍵決策說明
1. **Vite**: 選用 Vite 作為構建工具，提供極速的 HMR (Hot Module Replacement) 開發體驗。
2. **ESLint + Prettier**: 嚴格的代碼檢查與一致的格式化，確保團隊協作質量。
3. **GitHub Actions**: 實作自動化部署，減少人為錯誤。
4. **TypeScript**: 提供強大的類型檢查，減少運行時錯誤。
