/**
 * API Client for Grid Futures Trader
 * Handles HTTP communication with backend API
 */

class APIClient {
    constructor() {
        this.baseURL = '/api/v1';
        this.defaultHeaders = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        };
        this.requestInterceptors = [];
        this.responseInterceptors = [];
        this.retryAttempts = 3;
        this.retryDelay = 1000;
        
        this.setupInterceptors();
    }

    setupInterceptors() {
        // Format successful responses to {success: true, data: ...} format
        this.addResponseInterceptor(
            (response) => {
                return {
                    success: true,
                    data: response.data,
                    status: response.status,
                    statusText: response.statusText,
                    headers: response.headers
                };
            },
            (error) => this.handleResponseError(error)
        );
    }

    addRequestInterceptor(interceptor) {
        this.requestInterceptors.push(interceptor);
    }

    addResponseInterceptor(onFulfilled, onRejected) {
        this.responseInterceptors.push({ onFulfilled, onRejected });
    }

    async request(config) {
        // Apply request interceptors
        let finalConfig = { ...config };
        for (const interceptor of this.requestInterceptors) {
            finalConfig = await interceptor(finalConfig);
        }

        // Merge headers
        finalConfig.headers = {
            ...this.defaultHeaders,
            ...finalConfig.headers
        };

        // Build URL
        const url = finalConfig.url.startsWith('http') 
            ? finalConfig.url 
            : `${this.baseURL}${finalConfig.url}`;

        let lastError;
        
        // Retry logic
        for (let attempt = 0; attempt <= this.retryAttempts; attempt++) {
            try {
                const response = await fetch(url, {
                    method: finalConfig.method || 'GET',
                    headers: finalConfig.headers,
                    body: finalConfig.data ? JSON.stringify(finalConfig.data) : undefined,
                    signal: finalConfig.signal
                });

                let result = {
                    status: response.status,
                    statusText: response.statusText,
                    headers: response.headers,
                    config: finalConfig,
                    request: { url, method: finalConfig.method || 'GET' }
                };

                // Parse response body
                const contentType = response.headers.get('content-type');
                if (contentType && contentType.includes('application/json')) {
                    result.data = await response.json();
                } else {
                    result.data = await response.text();
                }

                // Apply response interceptors
                for (const interceptor of this.responseInterceptors) {
                    if (response.ok && interceptor.onFulfilled) {
                        result = await interceptor.onFulfilled(result);
                    } else if (!response.ok && interceptor.onRejected) {
                        result = await interceptor.onRejected(result);
                    }
                }

                if (!response.ok) {
                    throw new APIError(result.data?.message || 'Request failed', result);
                }

                return result;

            } catch (error) {
                lastError = error;
                
                // Don't retry on certain errors
                if (error instanceof APIError && !this.shouldRetry(error.response?.status)) {
                    throw error;
                }

                // Don't retry on last attempt
                if (attempt === this.retryAttempts) {
                    break;
                }

                // Wait before retry
                await this.delay(this.retryDelay * Math.pow(2, attempt));
            }
        }

        throw lastError;
    }

    shouldRetry(status) {
        // Retry on network errors and 5xx status codes
        return !status || status >= 500;
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    handleResponseError(error) {
        let errorMessage = 'Wystąpił błąd';
        
        if (error.response?.status === 403) {
            errorMessage = 'Brak uprawnień do wykonania tej operacji';
        } else if (error.response?.status >= 500) {
            errorMessage = 'Błąd serwera. Spróbuj ponownie później.';
        } else if (error.response?.data?.message) {
            errorMessage = error.response.data.message;
        } else if (error.message) {
            errorMessage = error.message;
        }
        
        this.showError(errorMessage);
        
        // Return error in expected format instead of rejecting
        return {
            success: false,
            error: errorMessage,
            status: error.response?.status,
            statusText: error.response?.statusText
        };
    }

    showError(message) {
        if (window.showToast) {
            window.showToast(message, 'error');
        } else {
            console.error(message);
        }
    }

    // HTTP Methods
    async get(url, config = {}) {
        return this.request({ ...config, method: 'GET', url });
    }

    async post(url, data, config = {}) {
        return this.request({ ...config, method: 'POST', url, data });
    }

    async put(url, data, config = {}) {
        return this.request({ ...config, method: 'PUT', url, data });
    }

    async patch(url, data, config = {}) {
        return this.request({ ...config, method: 'PATCH', url, data });
    }

    async delete(url, config = {}) {
        return this.request({ ...config, method: 'DELETE', url });
    }

    // Strategy API methods
    async getStrategies(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = `/strategies/${queryString ? `?${queryString}` : ''}`;
        return this.get(url);
    }

    async getStrategy(id) {
        return this.get(`/strategies/${id}`);
    }

    async createStrategy(data) {
        return this.post('/strategies/', data);
    }

    async updateStrategy(id, data) {
        return this.put(`/strategies/${id}`, data);
    }

    async deleteStrategy(id) {
        return this.delete(`/strategies/${id}`);
    }

    async activateStrategy(id) {
        return this.post(`/strategies/${id}/activate`);
    }

    async pauseStrategy(id) {
        return this.post(`/strategies/${id}/pause`);
    }

    async stopStrategy(id) {
        return this.post(`/strategies/${id}/stop`);
    }

    async cloneStrategy(id) {
        return this.post(`/strategies/${id}/clone`);
    }

    // Grid API methods
    async calculateGrid(params) {
        return this.post('/strategies/calculate-grid', params);
    }

    async recalculateGrid(strategyId, params) {
        return this.post(`/strategies/${strategyId}/grid/recalc`, params);
    }

    async getGridLevels(strategyId) {
        return this.get(`/strategies/${strategyId}/grid/levels`);
    }

    async cancelOrder(strategyId, orderId) {
        return this.post(`/strategies/${strategyId}/orders/${orderId}/cancel`);
    }

    // Stats API methods
    async getOverviewStats() {
        return this.get('/stats/overview');
    }

    async getStrategyStats(id, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = `/stats/strategy/${id}${queryString ? `?${queryString}` : ''}`;
        return this.get(url);
    }

    async getEvents(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = `/stats/events${queryString ? `?${queryString}` : ''}`;
        return this.get(url);
    }

    async getActiveStrategies(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = `/stats/active-strategies${queryString ? `?${queryString}` : ''}`;
        return this.get(url);
    }

    async getTopPerformers(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = `/stats/top-performers${queryString ? `?${queryString}` : ''}`;
        return this.get(url);
    }

    async getPerformanceData(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = `/stats/performance${queryString ? `?${queryString}` : ''}`;
        return this.get(url);
    }

    async pauseAllStrategies() {
        return this.post('/strategies/pause-all');
    }

    async getFills(strategyId, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = `/strategies/${strategyId}/fills${queryString ? `?${queryString}` : ''}`;
        return this.get(url);
    }

    // Exchange API methods
    async getSymbols() {
        return this.get('/exchange/symbols');
    }

    async getBalance() {
        return this.get('/exchange/balance');
    }

    async pingExchange() {
        return this.get('/exchange/ping');
    }

    async getMarketData(symbol) {
        return this.get(`/exchange/market/${symbol}`);
    }

    async getTicker(symbol) {
        return this.get(`/exchange/ticker/${symbol}`);
    }

    // Export methods
    async exportStrategy(id, format = 'csv') {
        const response = await this.get(`/strategies/${id}/export?format=${format}`, {
            headers: { 'Accept': 'text/csv' }
        });
        return response.data;
    }

    async exportStats(params = {}) {
        const queryString = new URLSearchParams({ ...params, format: 'csv' }).toString();
        const response = await this.get(`/stats/export?${queryString}`, {
            headers: { 'Accept': 'text/csv' }
        });
        return response.data;
    }

    // File upload helper
    async uploadFile(url, file, onProgress) {
        const formData = new FormData();
        formData.append('file', file);

        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            
            xhr.upload.addEventListener('progress', (event) => {
                if (event.lengthComputable && onProgress) {
                    const percentComplete = (event.loaded / event.total) * 100;
                    onProgress(percentComplete);
                }
            });

            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    try {
                        const response = JSON.parse(xhr.responseText);
                        resolve(response);
                    } catch (error) {
                        resolve(xhr.responseText);
                    }
                } else {
                    reject(new Error(`Upload failed: ${xhr.statusText}`));
                }
            });

            xhr.addEventListener('error', () => {
                reject(new Error('Upload failed'));
            });

            xhr.open('POST', `${this.baseURL}${url}`);
            xhr.send(formData);
        });
    }

    // Batch operations
    async batchRequest(requests) {
        const promises = requests.map(request => this.request(request));
        return Promise.allSettled(promises);
    }

    // Cancel request helper
    createCancelToken() {
        const controller = new AbortController();
        return {
            signal: controller.signal,
            cancel: (reason) => controller.abort(reason)
        };
    }
}

// Custom error class
class APIError extends Error {
    constructor(message, response) {
        super(message);
        this.name = 'APIError';
        this.response = response;
    }
}

// Make API client globally available
const api = new APIClient();
window.api = api;
window.APIClient = APIClient;
window.APIError = APIError;