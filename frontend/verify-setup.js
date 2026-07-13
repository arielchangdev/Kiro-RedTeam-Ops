const fs = require('fs');
const path = require('path');

console.log('🔍 驗證 React 前端框架設定...\n');

// 檢查必要檔案
const requiredFiles = [
  'package.json',
  'tsconfig.json',
  'public/index.html',
  'public/manifest.json',
  'src/index.tsx',
  'src/App.tsx',
  'src/App.css',
  'src/i18n/config.ts',
  'src/i18n/locales/zh-TW.json',
  'src/components/Layout/Layout.tsx',
  'src/pages/Dashboard/Dashboard.tsx',
  'src/pages/Exercise/ExerciseList.tsx',
  'src/pages/Exercise/ExerciseDetail.tsx',
  'src/pages/Reports/Reports.tsx',
  'README.md'
];

const testFiles = [
  'src/setupTests.ts',
  'src/App.test.tsx',
  'src/components/Layout/Layout.test.tsx',
  'src/pages/Dashboard/Dashboard.test.tsx',
  'src/pages/Exercise/ExerciseList.test.tsx',
  'src/pages/Reports/Reports.test.tsx',
  'src/utils/test-utils.tsx',
  'src/integration.test.tsx'
];

let allFilesExist = true;

console.log('📁 檢查核心檔案:');
requiredFiles.forEach(file => {
  const filePath = path.join(__dirname, file);
  const exists = fs.existsSync(filePath);
  console.log(`  ${exists ? '✅' : '❌'} ${file}`);
  if (!exists) allFilesExist = false;
});

console.log('\n🧪 檢查測試檔案:');
testFiles.forEach(file => {
  const filePath = path.join(__dirname, file);
  const exists = fs.existsSync(filePath);
  console.log(`  ${exists ? '✅' : '❌'} ${file}`);
  if (!exists) allFilesExist = false;
});

// 檢查 package.json 內容
console.log('\n📦 檢查 package.json 設定:');
try {
  const packageJson = JSON.parse(fs.readFileSync(path.join(__dirname, 'package.json'), 'utf8'));
  
  const requiredDeps = [
    'react',
    'react-dom',
    'react-i18next',
    'react-router-dom',
    'typescript',
    'antd',
    'i18next',
    'dayjs'
  ];
  
  requiredDeps.forEach(dep => {
    const exists = packageJson.dependencies && packageJson.dependencies[dep];
    console.log(`  ${exists ? '✅' : '❌'} ${dep}`);
    if (!exists) allFilesExist = false;
  });
  
  console.log(`  ✅ 專案名稱: ${packageJson.name}`);
  console.log(`  ✅ 版本: ${packageJson.version}`);
} catch (error) {
  console.log('  ❌ 無法讀取 package.json');
  allFilesExist = false;
}

// 檢查國際化設定
console.log('\n🌏 檢查國際化設定:');
try {
  const i18nConfig = fs.readFileSync(path.join(__dirname, 'src/i18n/locales/zh-TW.json'), 'utf8');
  const translations = JSON.parse(i18nConfig);
  
  const requiredSections = ['common', 'navigation', 'dashboard', 'exercise', 'reports'];
  requiredSections.forEach(section => {
    const exists = translations[section];
    console.log(`  ${exists ? '✅' : '❌'} ${section} 翻譯區塊`);
    if (!exists) allFilesExist = false;
  });
} catch (error) {
  console.log('  ❌ 無法讀取繁體中文翻譯檔案');
  allFilesExist = false;
}

// 檢查 TypeScript 設定
console.log('\n⚙️ 檢查 TypeScript 設定:');
try {
  const tsConfig = JSON.parse(fs.readFileSync(path.join(__dirname, 'tsconfig.json'), 'utf8'));
  console.log(`  ✅ 編譯目標: ${tsConfig.compilerOptions.target}`);
  console.log(`  ✅ JSX 模式: ${tsConfig.compilerOptions.jsx}`);
  console.log(`  ✅ 嚴格模式: ${tsConfig.compilerOptions.strict}`);
} catch (error) {
  console.log('  ❌ 無法讀取 tsconfig.json');
  allFilesExist = false;
}

console.log('\n' + '='.repeat(50));
if (allFilesExist) {
  console.log('🎉 React 前端框架設定完成！');
  console.log('\n📋 實作內容:');
  console.log('  ✅ 建立基礎 React 應用程式結構');
  console.log('  ✅ 實作繁體中文國際化支援');
  console.log('  ✅ 撰寫前端元件的單元測試');
  console.log('\n🚀 下一步:');
  console.log('  1. 執行 npm install 安裝依賴');
  console.log('  2. 執行 npm start 啟動開發伺服器');
  console.log('  3. 執行 npm test 運行測試');
} else {
  console.log('❌ 設定不完整，請檢查缺少的檔案');
}
console.log('='.repeat(50));