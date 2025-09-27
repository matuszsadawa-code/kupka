/**
 * Utility functions for Grid Futures Trader
 * Common helpers and formatters
 */

// Number formatting utilities
const NumberUtils = {
    // Format currency with proper decimal places
    formatCurrency(value, currency = 'USDT', decimals = 2) {
        if (value === null || value === undefined || isNaN(value)) {
            return `0.00 ${currency}`;
        }
        
        const num = parseFloat(value);
        return `${num.toLocaleString('pl-PL', {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        })} ${currency}`;
    },

    // Format percentage
    formatPercentage(value, decimals = 2, showSign = true) {
        if (value === null || value === undefined || isNaN(value)) {
            return '0.00%';
        }
        
        const num = parseFloat(value);
        const sign = showSign && num > 0 ? '+' : '';
        return `${sign}${num.toLocaleString('pl-PL', {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        })}%`;
    },

    // Format price with dynamic precision
    formatPrice(value, symbol = '') {
        if (value === null || value === undefined || isNaN(value)) {
            return '0.00';
        }
        
        const num = parseFloat(value);
        let decimals = 2;
        
        // Dynamic precision based on price range
        if (num < 0.01) {
            decimals = 6;
        } else if (num < 1) {
            decimals = 4;
        } else if (num < 100) {
            decimals = 3;
        }
        
        const formatted = num.toLocaleString('pl-PL', {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        });
        
        return symbol ? `${formatted} ${symbol}` : formatted;
    },

    // Format quantity
    formatQuantity(value, decimals = 4) {
        if (value === null || value === undefined || isNaN(value)) {
            return '0.0000';
        }
        
        const num = parseFloat(value);
        return num.toLocaleString('pl-PL', {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        });
    },

    // Format large numbers with K, M, B suffixes
    formatCompact(value, decimals = 1) {
        if (value === null || value === undefined || isNaN(value)) {
            return '0';
        }
        
        const num = Math.abs(parseFloat(value));
        const sign = value < 0 ? '-' : '';
        
        if (num >= 1e9) {
            return `${sign}${(num / 1e9).toFixed(decimals)}B`;
        } else if (num >= 1e6) {
            return `${sign}${(num / 1e6).toFixed(decimals)}M`;
        } else if (num >= 1e3) {
            return `${sign}${(num / 1e3).toFixed(decimals)}K`;
        }
        
        return `${sign}${num.toFixed(decimals)}`;
    },

    // Parse number from formatted string
    parseNumber(value) {
        if (typeof value === 'number') return value;
        if (!value) return 0;
        
        // Remove currency symbols, spaces, and use dot as decimal separator
        const cleaned = value.toString()
            .replace(/[^\d,.-]/g, '')
            .replace(',', '.');
            
        return parseFloat(cleaned) || 0;
    },

    // Calculate percentage change
    calculatePercentageChange(oldValue, newValue) {
        if (!oldValue || oldValue === 0) return 0;
        return ((newValue - oldValue) / oldValue) * 100;
    },

    // Round to specific decimal places
    roundTo(value, decimals = 2) {
        const factor = Math.pow(10, decimals);
        return Math.round(value * factor) / factor;
    }
};

// Date and time utilities
const DateUtils = {
    // Format date for display
    formatDate(date, format = 'datetime') {
        if (!date) return '-';
        
        const d = new Date(date);
        if (isNaN(d.getTime())) return '-';
        
        const options = {
            date: { 
                year: 'numeric', 
                month: '2-digit', 
                day: '2-digit' 
            },
            time: { 
                hour: '2-digit', 
                minute: '2-digit' 
            },
            datetime: { 
                year: 'numeric', 
                month: '2-digit', 
                day: '2-digit',
                hour: '2-digit', 
                minute: '2-digit' 
            },
            relative: null // Special case for relative time
        };
        
        if (format === 'relative') {
            return this.formatRelativeTime(d);
        }
        
        return d.toLocaleString('pl-PL', options[format] || options.datetime);
    },

    // Format relative time (e.g., "2 minutes ago")
    formatRelativeTime(date) {
        if (!date) return '-';
        
        const d = new Date(date);
        const now = new Date();
        const diffMs = now - d;
        const diffSec = Math.floor(diffMs / 1000);
        const diffMin = Math.floor(diffSec / 60);
        const diffHour = Math.floor(diffMin / 60);
        const diffDay = Math.floor(diffHour / 24);
        
        if (diffSec < 60) {
            return 'przed chwilą';
        } else if (diffMin < 60) {
            return `${diffMin} min temu`;
        } else if (diffHour < 24) {
            return `${diffHour} godz. temu`;
        } else if (diffDay < 7) {
            return `${diffDay} dni temu`;
        } else {
            return this.formatDate(date, 'date');
        }
    },

    // Get time range options for filters
    getTimeRangeOptions() {
        return [
            { value: '1h', label: '1 godzina' },
            { value: '4h', label: '4 godziny' },
            { value: '1d', label: '1 dzień' },
            { value: '3d', label: '3 dni' },
            { value: '1w', label: '1 tydzień' },
            { value: '1m', label: '1 miesiąc' },
            { value: '3m', label: '3 miesiące' },
            { value: 'all', label: 'Wszystko' }
        ];
    },

    // Convert time range to dates
    getDateRange(range) {
        const now = new Date();
        const start = new Date();
        
        switch (range) {
            case '1h':
                start.setHours(now.getHours() - 1);
                break;
            case '4h':
                start.setHours(now.getHours() - 4);
                break;
            case '1d':
                start.setDate(now.getDate() - 1);
                break;
            case '3d':
                start.setDate(now.getDate() - 3);
                break;
            case '1w':
                start.setDate(now.getDate() - 7);
                break;
            case '1m':
                start.setMonth(now.getMonth() - 1);
                break;
            case '3m':
                start.setMonth(now.getMonth() - 3);
                break;
            default:
                return { start: null, end: now };
        }
        
        return { start, end: now };
    }
};

// String utilities
const StringUtils = {
    // Truncate string with ellipsis
    truncate(str, length = 50, suffix = '...') {
        if (!str || str.length <= length) return str;
        return str.substring(0, length) + suffix;
    },

    // Capitalize first letter
    capitalize(str) {
        if (!str) return '';
        return str.charAt(0).toUpperCase() + str.slice(1);
    },

    // Convert to title case
    toTitleCase(str) {
        if (!str) return '';
        return str.replace(/\w\S*/g, (txt) => 
            txt.charAt(0).toUpperCase() + txt.substr(1).toLowerCase()
        );
    },

    // Generate random ID
    generateId(prefix = 'id') {
        return `${prefix}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    },

    // Escape HTML
    escapeHtml(str) {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    },

    // Format symbol (e.g., BTC_USDT -> BTC/USDT)
    formatSymbol(symbol) {
        if (!symbol) return '';
        return symbol.replace('_', '/');
    }
};

// Validation utilities
const ValidationUtils = {
    // Validate email
    isValidEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    },

    // Validate number
    isValidNumber(value, min = null, max = null) {
        const num = parseFloat(value);
        if (isNaN(num)) return false;
        if (min !== null && num < min) return false;
        if (max !== null && num > max) return false;
        return true;
    },

    // Validate percentage
    isValidPercentage(value, min = 0, max = 100) {
        return this.isValidNumber(value, min, max);
    },

    // Validate required field
    isRequired(value) {
        return value !== null && value !== undefined && value !== '';
    },

    // Validate symbol format
    isValidSymbol(symbol) {
        const re = /^[A-Z]+_USDT$/;
        return re.test(symbol);
    },

    // Get validation error message
    getErrorMessage(field, rule, params = {}) {
        const messages = {
            required: `Pole ${field} jest wymagane`,
            email: `Pole ${field} musi zawierać prawidłowy adres email`,
            number: `Pole ${field} musi być liczbą`,
            min: `Pole ${field} musi być większe lub równe ${params.min}`,
            max: `Pole ${field} musi być mniejsze lub równe ${params.max}`,
            range: `Pole ${field} musi być między ${params.min} a ${params.max}`,
            symbol: `Pole ${field} musi mieć format XXX_USDT`
        };
        
        return messages[rule] || `Nieprawidłowa wartość w polu ${field}`;
    }
};

// Array utilities
const ArrayUtils = {
    // Group array by key
    groupBy(array, key) {
        return array.reduce((groups, item) => {
            const group = item[key];
            groups[group] = groups[group] || [];
            groups[group].push(item);
            return groups;
        }, {});
    },

    // Sort array by multiple keys
    sortBy(array, ...keys) {
        return array.sort((a, b) => {
            for (const key of keys) {
                const aVal = a[key];
                const bVal = b[key];
                
                if (aVal < bVal) return -1;
                if (aVal > bVal) return 1;
            }
            return 0;
        });
    },

    // Get unique values
    unique(array, key = null) {
        if (key) {
            const seen = new Set();
            return array.filter(item => {
                const value = item[key];
                if (seen.has(value)) return false;
                seen.add(value);
                return true;
            });
        }
        return [...new Set(array)];
    },

    // Chunk array into smaller arrays
    chunk(array, size) {
        const chunks = [];
        for (let i = 0; i < array.length; i += size) {
            chunks.push(array.slice(i, i + size));
        }
        return chunks;
    }
};

// DOM utilities
const DOMUtils = {
    // Wait for element to exist
    waitForElement(selector, timeout = 5000) {
        return new Promise((resolve, reject) => {
            const element = document.querySelector(selector);
            if (element) {
                resolve(element);
                return;
            }

            const observer = new MutationObserver(() => {
                const element = document.querySelector(selector);
                if (element) {
                    observer.disconnect();
                    resolve(element);
                }
            });

            observer.observe(document.body, {
                childList: true,
                subtree: true
            });

            setTimeout(() => {
                observer.disconnect();
                reject(new Error(`Element ${selector} not found within ${timeout}ms`));
            }, timeout);
        });
    },

    // Smooth scroll to element
    scrollToElement(element, offset = 0) {
        const target = typeof element === 'string' ? document.querySelector(element) : element;
        if (!target) return;

        const targetPosition = target.getBoundingClientRect().top + window.pageYOffset - offset;
        window.scrollTo({
            top: targetPosition,
            behavior: 'smooth'
        });
    },

    // Check if element is in viewport
    isInViewport(element) {
        const rect = element.getBoundingClientRect();
        return (
            rect.top >= 0 &&
            rect.left >= 0 &&
            rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
            rect.right <= (window.innerWidth || document.documentElement.clientWidth)
        );
    },

    // Debounce function
    debounce(func, wait, immediate = false) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                timeout = null;
                if (!immediate) func(...args);
            };
            const callNow = immediate && !timeout;
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
            if (callNow) func(...args);
        };
    },

    // Throttle function
    throttle(func, limit) {
        let inThrottle;
        return function(...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }
};

// Storage utilities
const StorageUtils = {
    // Local storage with JSON support
    setItem(key, value) {
        try {
            localStorage.setItem(key, JSON.stringify(value));
            return true;
        } catch (error) {
            console.error('Error saving to localStorage:', error);
            return false;
        }
    },

    getItem(key, defaultValue = null) {
        try {
            const item = localStorage.getItem(key);
            return item ? JSON.parse(item) : defaultValue;
        } catch (error) {
            console.error('Error reading from localStorage:', error);
            return defaultValue;
        }
    },

    removeItem(key) {
        try {
            localStorage.removeItem(key);
            return true;
        } catch (error) {
            console.error('Error removing from localStorage:', error);
            return false;
        }
    },

    // Session storage
    setSessionItem(key, value) {
        try {
            sessionStorage.setItem(key, JSON.stringify(value));
            return true;
        } catch (error) {
            console.error('Error saving to sessionStorage:', error);
            return false;
        }
    },

    getSessionItem(key, defaultValue = null) {
        try {
            const item = sessionStorage.getItem(key);
            return item ? JSON.parse(item) : defaultValue;
        } catch (error) {
            console.error('Error reading from sessionStorage:', error);
            return defaultValue;
        }
    }
};

// Color utilities for charts and UI
const ColorUtils = {
    // Get color based on value (positive/negative)
    getValueColor(value, positiveColor = '#10b981', negativeColor = '#ef4444', neutralColor = '#6b7280') {
        if (value > 0) return positiveColor;
        if (value < 0) return negativeColor;
        return neutralColor;
    },

    // Generate color palette
    generatePalette(count, baseHue = 180) {
        const colors = [];
        for (let i = 0; i < count; i++) {
            const hue = (baseHue + (i * 360 / count)) % 360;
            colors.push(`hsl(${hue}, 70%, 50%)`);
        }
        return colors;
    },

    // Convert hex to rgba
    hexToRgba(hex, alpha = 1) {
        const r = parseInt(hex.slice(1, 3), 16);
        const g = parseInt(hex.slice(3, 5), 16);
        const b = parseInt(hex.slice(5, 7), 16);
        return `rgba(${r}, ${g}, ${b}, ${alpha})`;
    }
};

// Export utilities
const Utils = {
    Number: NumberUtils,
    Date: DateUtils,
    String: StringUtils,
    Validation: ValidationUtils,
    Array: ArrayUtils,
    DOM: DOMUtils,
    Storage: StorageUtils,
    Color: ColorUtils
};

// Export utilities
window.Utils = Utils;
window.formatCurrency = Utils.formatCurrency;
window.formatPercent = Utils.formatPercent;
window.formatNumber = Utils.formatNumber;
window.formatDate = Utils.formatDate;
window.formatTime = Utils.formatTime;
window.formatDateTime = Utils.formatDateTime;
window.debounce = Utils.debounce;
window.throttle = Utils.throttle;
window.validateEmail = Utils.validateEmail;
window.validateNumber = Utils.validateNumber;