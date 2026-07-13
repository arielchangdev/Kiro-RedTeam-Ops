# CRM系統設計文件

## 概述

內部CRM系統採用現代化的全端架構，使用React前端、Node.js/Express後端，以及MongoDB資料庫。系統設計重點在於提供直觀的使用者體驗、高效的資料管理，以及可擴展的架構設計。

## 系統架構

### 整體架構圖

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   前端 (React)   │◄──►│  後端 (Node.js)  │◄──►│ 資料庫 (MongoDB) │
│                 │    │                 │    │                 │
│ - 客戶管理介面   │    │ - REST API      │    │ - 客戶資料       │
│ - 訂單管理介面   │    │ - 業務邏輯       │    │ - 訂單資料       │
│ - 儀表板        │    │ - 驗證授權       │    │ - 使用者資料     │
│ - 報表圖表      │    │ - 提醒服務       │    │ - 操作日誌       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 技術堆疊

**前端:**
- React 18 + TypeScript
- Material-UI 或 Ant Design (UI組件庫)
- React Router (路由管理)
- Axios (HTTP客戶端)
- Chart.js 或 Recharts (圖表庫)
- React Query (狀態管理和快取)

**後端:**
- Node.js + Express.js
- TypeScript
- JWT (身份驗證)
- LDAP.js (Active Directory整合)
- Passport.js (身份驗證策略)
- Mongoose (MongoDB ODM)
- Node-cron (定時任務)
- Joi (資料驗證)

**資料庫:**
- MongoDB (主要資料庫)
- Redis (快取和會話管理)

**部署:**
- Docker + Docker Compose
- Nginx (反向代理)

## 組件和介面

### 前端組件架構

```
src/
├── components/
│   ├── common/           # 共用組件
│   │   ├── Layout/
│   │   ├── Header/
│   │   ├── Sidebar/
│   │   └── Loading/
│   ├── customers/        # 客戶管理組件
│   │   ├── CustomerList/
│   │   ├── CustomerForm/
│   │   └── CustomerDetail/
│   ├── orders/          # 訂單管理組件
│   │   ├── OrderList/
│   │   ├── OrderForm/
│   │   └── OrderDetail/
│   ├── dashboard/       # 儀表板組件
│   │   ├── SalesChart/
│   │   ├── OrderStatus/
│   │   └── WarrantyAlerts/
│   └── charts/          # 圖表組件
├── pages/               # 頁面組件
├── services/            # API服務
├── hooks/               # 自定義Hooks
├── utils/               # 工具函數
└── types/               # TypeScript類型定義
```

### 後端API架構

```
src/
├── controllers/         # 控制器
│   ├── authController.js
│   ├── customerController.js
│   ├── orderController.js
│   └── dashboardController.js
├── models/             # 資料模型
│   ├── User.js
│   ├── Customer.js
│   ├── Order.js
│   └── AuditLog.js
├── routes/             # 路由定義
├── middleware/         # 中間件
├── services/           # 業務邏輯服務
│   ├── adService.js    # Active Directory服務
│   ├── authService.js  # 身份驗證服務
│   └── notificationService.js
├── utils/              # 工具函數
└── config/             # 配置文件
    ├── database.js
    ├── auth.js
    └── ldap.js         # LDAP/AD配置
```

### 主要API端點

```
POST   /api/auth/login           # AD使用者登入
POST   /api/auth/logout          # 使用者登出
GET    /api/auth/profile         # 獲取使用者資料
POST   /api/auth/verify-ad       # 驗證AD使用者身份

GET    /api/customers            # 獲取客戶列表
POST   /api/customers            # 建立新客戶
GET    /api/customers/:id        # 獲取客戶詳細資料
PUT    /api/customers/:id        # 更新客戶資料
DELETE /api/customers/:id        # 刪除客戶

GET    /api/orders               # 獲取訂單列表
POST   /api/orders               # 建立新訂單
GET    /api/orders/:id           # 獲取訂單詳細資料
PUT    /api/orders/:id           # 更新訂單資料
PUT    /api/orders/:id/status    # 更新訂單狀態

GET    /api/dashboard/stats      # 獲取儀表板統計資料
GET    /api/dashboard/charts     # 獲取圖表資料
GET    /api/dashboard/alerts     # 獲取保固提醒
```

## 資料模型

### 使用者模型 (User)

```javascript
{
  _id: ObjectId,
  username: String,        // 使用者名稱 (AD帳號)
  email: String,           // 電子郵件 (@cloudsafe.com.tw)
  displayName: String,     // 顯示名稱 (從AD取得)
  department: String,      // 部門 (從AD取得)
  adObjectId: String,      // AD物件ID
  role: String,            // 角色 (admin, sales)
  isActive: Boolean,       // 帳號狀態
  lastLoginAt: Date,       // 最後登入時間
  createdAt: Date,
  updatedAt: Date
}
```

### 客戶模型 (Customer)

```javascript
{
  _id: ObjectId,
  customerCode: String,    // 客戶編號 (自動生成)
  companyName: String,     // 公司名稱
  contactPerson: String,   // 聯絡窗口
  email: String,           // 電子郵件
  phone: String,           // 電話號碼
  address: String,         // 地址
  industry: String,        // 產業類別
  notes: String,           // 備註
  assignedTo: ObjectId,    // 負責業務人員ID
  totalValue: Number,      // 總交易金額
  lastOrderDate: Date,     // 最後訂單日期
  createdAt: Date,
  updatedAt: Date
}
```

### 訂單模型 (Order)

```javascript
{
  _id: ObjectId,
  orderNumber: String,     // 訂單編號 (自動生成)
  customerId: ObjectId,    // 客戶ID
  products: [{
    name: String,          // 產品名稱
    quantity: Number,      // 數量
    unitPrice: Number,     // 單價
    totalPrice: Number     // 小計
  }],
  totalAmount: Number,     // 總金額
  status: String,          // 狀態 (詢價中, 已報價, 已確認, 生產中, 已出貨, 已完成, 已取消)
  warrantyStartDate: Date, // 保固開始日期
  warrantyPeriod: Number,  // 保固期長度 (月)
  warrantyEndDate: Date,   // 保固到期日期
  assignedTo: ObjectId,    // 負責業務人員ID
  notes: String,           // 備註
  createdAt: Date,
  updatedAt: Date
}
```

### 操作日誌模型 (AuditLog)

```javascript
{
  _id: ObjectId,
  userId: ObjectId,        // 操作使用者ID
  action: String,          // 操作類型 (create, update, delete)
  resourceType: String,    // 資源類型 (customer, order)
  resourceId: ObjectId,    // 資源ID
  changes: Object,         // 變更內容
  ipAddress: String,       // IP地址
  userAgent: String,       // 瀏覽器資訊
  createdAt: Date
}
```

## 錯誤處理

### 前端錯誤處理

1. **API錯誤處理**: 使用Axios攔截器統一處理HTTP錯誤
2. **表單驗證**: 使用React Hook Form進行即時驗證
3. **錯誤邊界**: 使用React Error Boundary捕獲組件錯誤
4. **使用者友善訊息**: 將技術錯誤轉換為使用者可理解的訊息

### 後端錯誤處理

1. **全域錯誤處理中間件**: 統一處理未捕獲的錯誤
2. **資料驗證**: 使用Joi進行請求資料驗證
3. **資料庫錯誤**: 處理MongoDB連接和查詢錯誤
4. **業務邏輯錯誤**: 自定義錯誤類別處理業務規則違反

### 錯誤回應格式

```javascript
{
  success: false,
  error: {
    code: "VALIDATION_ERROR",
    message: "資料驗證失敗",
    details: {
      field: "email",
      message: "電子郵件格式不正確"
    }
  }
}
```

## 測試策略

### 前端測試

1. **單元測試**: 使用Jest + React Testing Library測試組件
2. **整合測試**: 測試組件間的互動和API整合
3. **E2E測試**: 使用Cypress測試完整使用者流程
4. **視覺回歸測試**: 使用Storybook進行UI組件測試

### 後端測試

1. **單元測試**: 使用Jest測試控制器和服務函數
2. **整合測試**: 測試API端點和資料庫操作
3. **負載測試**: 使用Artillery測試系統效能
4. **安全測試**: 測試身份驗證和授權機制

### 測試覆蓋率目標

- 單元測試覆蓋率: ≥ 80%
- 整合測試覆蓋率: ≥ 70%
- 關鍵業務流程E2E測試覆蓋率: 100%

## 安全性設計

### 身份驗證和授權

1. **Active Directory整合**: 使用LDAP協議整合公司AD，限制只有@cloudsafe.com.tw網域的員工可以登入
2. **JWT Token**: 使用JWT進行無狀態身份驗證
3. **角色權限**: 實作基於角色的存取控制 (RBAC)
4. **單一登入 (SSO)**: 支援與公司現有AD環境的單一登入
5. **會話管理**: 使用Redis儲存會話資訊

### 資料安全

1. **輸入驗證**: 所有使用者輸入都進行嚴格驗證
2. **SQL注入防護**: 使用Mongoose ODM防止注入攻擊
3. **XSS防護**: 對輸出資料進行適當編碼
4. **CSRF防護**: 實作CSRF Token驗證

### 資料隱私

1. **資料加密**: 敏感資料在資料庫中加密儲存
2. **存取日誌**: 記錄所有資料存取和修改操作
3. **資料備份**: 定期備份並加密備份檔案
4. **資料保留**: 實作資料保留和刪除政策

## 效能優化

### 前端優化

1. **程式碼分割**: 使用React.lazy進行路由層級的程式碼分割
2. **快取策略**: 使用React Query進行資料快取
3. **圖片優化**: 使用WebP格式和懶載入
4. **打包優化**: 使用Webpack進行程式碼壓縮和優化

### 後端優化

1. **資料庫索引**: 為常用查詢欄位建立索引
2. **查詢優化**: 使用聚合管道優化複雜查詢
3. **快取層**: 使用Redis快取頻繁查詢的資料
4. **連接池**: 配置適當的資料庫連接池大小

### 監控和警報

1. **效能監控**: 使用APM工具監控應用程式效能
2. **資料庫監控**: 監控MongoDB查詢效能和資源使用
3. **錯誤追蹤**: 使用Sentry進行錯誤監控和追蹤
4. **業務指標**: 監控關鍵業務指標和使用者行為

## 部署架構

### 開發環境

```yaml
version: '3.8'
services:
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    volumes:
      - ./frontend:/app
  
  backend:
    build: ./backend
    ports:
      - "5000:5000"
    environment:
      - NODE_ENV=development
    volumes:
      - ./backend:/app
  
  mongodb:
    image: mongo:5.0
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db
  
  redis:
    image: redis:6.2
    ports:
      - "6379:6379"
```

### 生產環境

```yaml
version: '3.8'
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/ssl
  
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.prod
    expose:
      - "3000"
  
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    expose:
      - "5000"
    environment:
      - NODE_ENV=production
  
  mongodb:
    image: mongo:5.0
    volumes:
      - mongodb_data:/data/db
    restart: unless-stopped
  
  redis:
    image: redis:6.2
    volumes:
      - redis_data:/data
    restart: unless-stopped
```

## Active Directory整合設計

### LDAP配置

```javascript
// config/ldap.js
module.exports = {
  url: 'ldap://dc.cloudsafe.com.tw:389',
  baseDN: 'DC=cloudsafe,DC=com,DC=tw',
  username: 'CN=crm-service,OU=Service Accounts,DC=cloudsafe,DC=com,DC=tw',
  password: process.env.LDAP_PASSWORD,
  searchFilter: '(&(objectClass=user)(mail={{username}}@cloudsafe.com.tw))',
  searchAttributes: ['displayName', 'mail', 'department', 'objectGUID']
};
```

### 身份驗證流程

1. **使用者登入**: 使用者輸入帳號密碼 (不含@cloudsafe.com.tw)
2. **AD驗證**: 系統自動加上網域後綴，向AD伺服器驗證
3. **使用者資料同步**: 從AD取得使用者基本資料並同步到本地資料庫
4. **JWT簽發**: 驗證成功後簽發JWT Token
5. **角色授權**: 根據本地資料庫的角色設定進行授權

### 安全考量

1. **網域限制**: 只允許@cloudsafe.com.tw網域的使用者登入
2. **服務帳號**: 使用專用的服務帳號進行LDAP查詢
3. **連線加密**: 使用LDAPS (LDAP over SSL) 加密連線
4. **密碼政策**: 遵循公司AD密碼政策
5. **帳號鎖定**: 整合AD的帳號鎖定機制

## 保固提醒系統設計

### 提醒機制

1. **定時任務**: 使用node-cron每日檢查保固到期狀況
2. **提醒等級**:
   - 30天前: 一般提醒 (黃色標示)
   - 7天前: 緊急提醒 (紅色標示)
   - 當日: 即時通知 (彈出視窗)

3. **通知方式**:
   - 儀表板警示標章
   - 系統內訊息通知
   - 電子郵件提醒 (可選)

### 提醒資料結構

```javascript
{
  _id: ObjectId,
  orderId: ObjectId,
  customerId: ObjectId,
  alertType: String,       // "warranty_30days", "warranty_7days", "warranty_expired"
  message: String,         // 提醒訊息
  isRead: Boolean,         // 是否已讀
  createdAt: Date,
  expiresAt: Date         // 提醒過期時間
}
```

這個設計提供了完整的CRM系統架構，涵蓋了所有需求功能，並考慮了擴展性、安全性和效能優化。