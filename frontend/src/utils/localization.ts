/**
 * Localization utilities for Taiwan-specific formatting
 */
import dayjs from 'dayjs';
import 'dayjs/locale/zh-tw';
import relativeTime from 'dayjs/plugin/relativeTime';
import customParseFormat from 'dayjs/plugin/customParseFormat';
import { useTranslation } from 'react-i18next';

// Configure dayjs
dayjs.extend(relativeTime);
dayjs.extend(customParseFormat);
dayjs.locale('zh-tw');

/**
 * Taiwan-specific date and time formatting utilities
 */
export class TaiwanDateFormatter {
  /**
   * Format date in Taiwan format (YYYY年MM月DD日)
   */
  static formatDate(date: Date | string | number): string {
    return dayjs(date).format('YYYY年MM月DD日');
  }

  /**
   * Format time in 24-hour format
   */
  static formatTime(date: Date | string | number): string {
    return dayjs(date).format('HH:mm:ss');
  }

  /**
   * Format datetime in Taiwan format
   */
  static formatDateTime(date: Date | string | number): string {
    return dayjs(date).format('YYYY年MM月DD日 HH:mm:ss');
  }

  /**
   * Format date in short format (MM/DD)
   */
  static formatDateShort(date: Date | string | number): string {
    return dayjs(date).format('MM/DD');
  }

  /**
   * Format time in short format (HH:mm)
   */
  static formatTimeShort(date: Date | string | number): string {
    return dayjs(date).format('HH:mm');
  }

  /**
   * Format datetime in short format
   */
  static formatDateTimeShort(date: Date | string | number): string {
    return dayjs(date).format('MM/DD HH:mm');
  }

  /**
   * Format relative time (e.g., "3分鐘前")
   */
  static formatRelativeTime(date: Date | string | number): string {
    return dayjs(date).fromNow();
  }

  /**
   * Format month and year (YYYY年MM月)
   */
  static formatMonthYear(date: Date | string | number): string {
    return dayjs(date).format('YYYY年MM月');
  }

  /**
   * Format year only (YYYY年)
   */
  static formatYear(date: Date | string | number): string {
    return dayjs(date).format('YYYY年');
  }

  /**
   * Get weekday name in Traditional Chinese
   */
  static getWeekdayName(date: Date | string | number): string {
    const weekdays = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];
    return weekdays[dayjs(date).day()];
  }

  /**
   * Get month name in Traditional Chinese
   */
  static getMonthName(date: Date | string | number): string {
    const months = [
      '一月', '二月', '三月', '四月', '五月', '六月',
      '七月', '八月', '九月', '十月', '十一月', '十二月'
    ];
    return months[dayjs(date).month()];
  }
}

/**
 * Taiwan-specific number formatting utilities
 */
export class TaiwanNumberFormatter {
  /**
   * Format number with Taiwan locale
   */
  static formatNumber(value: number): string {
    return new Intl.NumberFormat('zh-TW').format(value);
  }

  /**
   * Format currency in New Taiwan Dollar
   */
  static formatCurrency(value: number): string {
    return new Intl.NumberFormat('zh-TW', {
      style: 'currency',
      currency: 'TWD',
      currencyDisplay: 'symbol'
    }).format(value);
  }

  /**
   * Format percentage
   */
  static formatPercentage(value: number, decimals: number = 1): string {
    return new Intl.NumberFormat('zh-TW', {
      style: 'percent',
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    }).format(value / 100);
  }

  /**
   * Format file size in bytes
   */
  static formatBytes(bytes: number): string {
    if (bytes === 0) return '0 位元組';

    const k = 1024;
    const sizes = ['位元組', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));

    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  /**
   * Format duration in Chinese
   */
  static formatDuration(seconds: number): string {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;

    const parts = [];
    if (hours > 0) parts.push(`${hours}小時`);
    if (minutes > 0) parts.push(`${minutes}分鐘`);
    if (secs > 0 || parts.length === 0) parts.push(`${secs}秒`);

    return parts.join('');
  }

  /**
   * Format count with appropriate unit
   */
  static formatCount(count: number, unit: string = '個'): string {
    return `${this.formatNumber(count)}${unit}`;
  }

  /**
   * Format IP address with label
   */
  static formatIpAddress(ip: string): string {
    return `IP 位址：${ip}`;
  }

  /**
   * Format port number with label
   */
  static formatPort(port: number | string): string {
    return `連接埠：${port}`;
  }

  /**
   * Format CVSS score with severity
   */
  static formatCvssScore(score: number): string {
    let severity = '';
    if (score >= 9.0) severity = '嚴重';
    else if (score >= 7.0) severity = '高風險';
    else if (score >= 4.0) severity = '中風險';
    else if (score >= 0.1) severity = '低風險';
    else severity = '資訊';
    
    return `${score.toFixed(1)} (${severity})`;
  }

  /**
   * Format risk score as percentage
   */
  static formatRiskScore(score: number): string {
    return `風險評分：${this.formatPercentage(score)}`;
  }

  /**
   * Format Taiwan phone number
   */
  static formatTaiwanPhone(phone: string): string {
    // Remove all non-digit characters
    const digits = phone.replace(/\D/g, '');
    
    // Taiwan mobile number (10 digits starting with 09)
    if (digits.length === 10 && digits.startsWith('09')) {
      return `${digits.slice(0, 4)}-${digits.slice(4, 7)}-${digits.slice(7)}`;
    }
    
    // Taiwan landline with area code (9-10 digits)
    if (digits.length >= 9) {
      if (digits.length === 9) {
        return `${digits.slice(0, 2)}-${digits.slice(2, 5)}-${digits.slice(5)}`;
      } else {
        return `${digits.slice(0, 3)}-${digits.slice(3, 6)}-${digits.slice(6)}`;
      }
    }
    
    return phone;
  }

  /**
   * Format Taiwan ID number
   */
  static formatTaiwanId(taiwanId: string): string {
    const cleanId = taiwanId.replace(/\s/g, '').toUpperCase();
    
    if (cleanId.length === 10 && /^[A-Z]\d{9}$/.test(cleanId)) {
      return `${cleanId[0]}${cleanId.slice(1, 4)}${cleanId.slice(4, 7)}${cleanId.slice(7)}`;
    }
    
    return taiwanId;
  }
}

/**
 * Hook for localized formatting functions
 */
export const useLocalization = () => {
  const { t } = useTranslation();

  return {
    formatDate: TaiwanDateFormatter.formatDate,
    formatTime: TaiwanDateFormatter.formatTime,
    formatDateTime: TaiwanDateFormatter.formatDateTime,
    formatDateShort: TaiwanDateFormatter.formatDateShort,
    formatTimeShort: TaiwanDateFormatter.formatTimeShort,
    formatDateTimeShort: TaiwanDateFormatter.formatDateTimeShort,
    formatRelativeTime: TaiwanDateFormatter.formatRelativeTime,
    formatMonthYear: TaiwanDateFormatter.formatMonthYear,
    formatYear: TaiwanDateFormatter.formatYear,
    getWeekdayName: TaiwanDateFormatter.getWeekdayName,
    getMonthName: TaiwanDateFormatter.getMonthName,
    formatNumber: TaiwanNumberFormatter.formatNumber,
    formatCurrency: TaiwanNumberFormatter.formatCurrency,
    formatPercentage: TaiwanNumberFormatter.formatPercentage,
    formatBytes: TaiwanNumberFormatter.formatBytes,
    formatDuration: TaiwanNumberFormatter.formatDuration,
    formatCount: TaiwanNumberFormatter.formatCount,
    formatSeverity: (severity: string) => t(`security.findings.${severity.toLowerCase()}`),
    formatExerciseStatus: (status: string) => t(`exercise.status.${status.toLowerCase()}`),
    formatExercisePhase: (phase: string) => t(`exercise.phases.${phase.toLowerCase()}`),
    formatReportType: (type: string) => t(`reports.types.${type.toLowerCase()}`),
    formatRegion: (code: string) => TaiwanRegions.getRegionName(code),
    formatIndustry: (code: string) => TaiwanIndustries.getIndustryName(code),
    formatCompliance: (code: string) => t(`taiwan.compliance.${code}`),
    t
  };
};

/**
 * Taiwan region utilities
 */
export const TaiwanRegions = {
  /**
   * Get all Taiwan regions
   */
  getAllRegions(): Array<{ code: string; name: string }> {
    return [
      { code: 'TPE', name: '台北市' },
      { code: 'NTP', name: '新北市' },
      { code: 'TYC', name: '桃園市' },
      { code: 'TCH', name: '台中市' },
      { code: 'TNN', name: '台南市' },
      { code: 'KHH', name: '高雄市' },
      { code: 'KEE', name: '基隆市' },
      { code: 'HSC', name: '新竹市' },
      { code: 'CYI', name: '嘉義市' },
      { code: 'HSQ', name: '新竹縣' },
      { code: 'MIA', name: '苗栗縣' },
      { code: 'CHA', name: '彰化縣' },
      { code: 'NAN', name: '南投縣' },
      { code: 'YUN', name: '雲林縣' },
      { code: 'CYQ', name: '嘉義縣' },
      { code: 'PIF', name: '屏東縣' },
      { code: 'ILA', name: '宜蘭縣' },
      { code: 'HUA', name: '花蓮縣' },
      { code: 'TTT', name: '台東縣' },
      { code: 'PEN', name: '澎湖縣' },
      { code: 'KIN', name: '金門縣' },
      { code: 'LIE', name: '連江縣' }
    ];
  },

  /**
   * Get region name by code
   */
  getRegionName(code: string): string {
    const region = this.getAllRegions().find(r => r.code === code);
    return region ? region.name : code;
  }
};

/**
 * Taiwan industry utilities
 */
export const TaiwanIndustries = {
  /**
   * Get all Taiwan industries
   */
  getAllIndustries(): Array<{ code: string; name: string }> {
    return [
      { code: 'manufacturing', name: '製造業' },
      { code: 'technology', name: '科技業' },
      { code: 'finance', name: '金融業' },
      { code: 'healthcare', name: '醫療保健業' },
      { code: 'education', name: '教育業' },
      { code: 'retail', name: '零售業' },
      { code: 'hospitality', name: '餐旅業' },
      { code: 'construction', name: '營建業' },
      { code: 'transportation', name: '運輸業' },
      { code: 'telecommunications', name: '電信業' },
      { code: 'energy', name: '能源業' },
      { code: 'agriculture', name: '農業' },
      { code: 'government', name: '政府機關' },
      { code: 'nonprofit', name: '非營利組織' }
    ];
  },

  /**
   * Get industry name by code
   */
  getIndustryName(code: string): string {
    const industry = this.getAllIndustries().find(i => i.code === code);
    return industry ? industry.name : code;
  }
};