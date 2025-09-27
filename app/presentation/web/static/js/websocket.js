/**
 * WebSocket Manager for Grid Futures Trader
 * Handles real-time communication with backend
 */

class WebSocketManager {
    constructor() {
        this.ws = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.isConnected = false;
        this.subscribers = new Map();
        this.heartbeatInterval = null;
        this.lastHeartbeat = null;
        
        this.init();
    }

    init() {
        this.connect();
        this.setupHeartbeat();
        this.setupStatusChecking();
    }

    connect() {
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/stream`;
            
            this.ws = new WebSocket(wsUrl);
            this.setupEventHandlers();
            
        } catch (error) {
            console.error('WebSocket connection error:', error);
            this.scheduleReconnect();
        }
    }

    setupEventHandlers() {
        this.ws.onopen = (event) => {
            console.log('WebSocket connected');
            this.isConnected = true;
            this.reconnectAttempts = 0;
            this.updateConnectionStatus(true);
            
            // Subscribe to default channels
            this.subscribeToDefaults();
            
            // Check all module statuses
            this.checkModuleStatuses();
        };

        this.ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.handleMessage(data);
            } catch (error) {
                console.error('Error parsing WebSocket message:', error);
            }
        };

        this.ws.onclose = (event) => {
            console.log('WebSocket disconnected:', event.code, event.reason);
            this.isConnected = false;
            this.updateConnectionStatus(false);
            
            if (!event.wasClean && this.reconnectAttempts < this.maxReconnectAttempts) {
                this.scheduleReconnect();
            }
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            this.updateConnectionStatus(false);
        };
    }

    handleMessage(data) {
        // Update last heartbeat
        if (data.type === 'heartbeat') {
            this.lastHeartbeat = Date.now();
            return;
        }

        // Route message to subscribers
        const subscribers = this.subscribers.get(data.type) || [];
        subscribers.forEach(callback => {
            try {
                callback(data);
            } catch (error) {
                console.error('Error in WebSocket subscriber:', error);
            }
        });

        // Handle global events
        this.handleGlobalEvents(data);
    }

    handleGlobalEvents(data) {
        switch (data.type) {
            case 'strategy_update':
                this.updateStrategyStatus(data);
                break;
            case 'order_update':
                this.updateOrderStatus(data);
                break;
            case 'fill_update':
                this.handleFillUpdate(data);
                break;
            case 'price_update':
                this.updatePrices(data);
                break;
            case 'balance_update':
                this.updateBalance(data);
                break;
            case 'error':
                this.handleError(data);
                break;
            case 'notification':
                this.showNotification(data);
                break;
        }
    }

    subscribe(eventType, callback) {
        if (!this.subscribers.has(eventType)) {
            this.subscribers.set(eventType, []);
        }
        this.subscribers.get(eventType).push(callback);
        
        // Send subscription message to server
        this.send({
            type: 'subscribe',
            channel: eventType
        });
    }

    unsubscribe(eventType, callback) {
        const subscribers = this.subscribers.get(eventType);
        if (subscribers) {
            const index = subscribers.indexOf(callback);
            if (index > -1) {
                subscribers.splice(index, 1);
            }
            
            if (subscribers.length === 0) {
                this.subscribers.delete(eventType);
                // Send unsubscription message to server
                this.send({
                    type: 'unsubscribe',
                    channel: eventType
                });
            }
        }
    }

    send(data) {
        if (this.isConnected && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        } else {
            console.warn('WebSocket not connected, message not sent:', data);
        }
    }



    subscribeToDefaults() {
        // Subscribe to default channels
        this.subscribe('global_stats', () => {});
        this.subscribe('price_updates', () => {});
        this.subscribe('notifications', () => {});
    }

    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('Max reconnection attempts reached');
            this.showReconnectError();
            return;
        }

        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
        
        console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);
        
        setTimeout(() => {
            this.connect();
        }, delay);
    }

    setupHeartbeat() {
        this.heartbeatInterval = setInterval(() => {
            if (this.isConnected) {
                this.send({ type: 'ping' });
                
                // Check if we received a recent heartbeat
                if (this.lastHeartbeat && Date.now() - this.lastHeartbeat > 30000) {
                    console.warn('No heartbeat received, connection may be stale');
                    this.ws.close();
                }
            }
        }, 10000); // Send ping every 10 seconds
    }

    setupStatusChecking() {
        // Initial status check after a short delay
        setTimeout(() => {
            this.checkModuleStatuses();
        }, 2000);

        // Periodic status checks every 30 seconds
        this.statusCheckInterval = setInterval(() => {
            this.checkModuleStatuses();
        }, 30000);
    }

    updateConnectionStatus(connected) {
        // Update legacy single status element if exists
        const statusElement = document.getElementById('connection-status');
        if (statusElement) {
            statusElement.className = connected ? 'status-connected' : 'status-disconnected';
            statusElement.textContent = connected ? 'Połączono' : 'Rozłączono';
        }

        // Update connection indicator in topbar
        const indicator = document.querySelector('.connection-indicator');
        if (indicator) {
            indicator.className = `connection-indicator ${connected ? 'connected' : 'disconnected'}`;
        }

        // Update multi-module status - WebSocket module
        this.updateModuleStatus('websocket', connected ? 'online' : 'offline');
    }

    updateModuleStatus(moduleId, status, details = null) {
        const moduleElement = document.getElementById(`status-${moduleId}`);
        if (!moduleElement) return;

        // Remove all status classes
        moduleElement.classList.remove('online', 'offline', 'connecting', 'unknown', 'loading');
        
        // Add new status class
        moduleElement.classList.add(status);

        // Update status dot
        const statusDot = moduleElement.querySelector('.status-dot');
        if (statusDot) {
            statusDot.classList.remove('online', 'offline', 'connecting', 'unknown');
            statusDot.classList.add(status);
        }

        // Update tooltip with details if provided
        if (details) {
            moduleElement.title = `${moduleElement.title.split(':')[0]}: ${details}`;
        }

        // Update overall status summary
        this.updateStatusSummary();
    }

    updateStatusSummary() {
        const modules = document.querySelectorAll('.status-module');
        let onlineCount = 0;
        let totalCount = modules.length;

        modules.forEach(module => {
            if (module.classList.contains('online')) {
                onlineCount++;
            }
        });

        // Update summary if exists
        const summary = document.querySelector('.status-summary');
        if (summary) {
            summary.classList.remove('all-online', 'partial-online', 'all-offline');
            
            if (onlineCount === totalCount) {
                summary.classList.add('all-online');
            } else if (onlineCount > 0) {
                summary.classList.add('partial-online');
            } else {
                summary.classList.add('all-offline');
            }
        }
    }

    checkModuleStatuses() {
        // Check database status
        this.checkDatabaseStatus();
        
        // Check BingX API status
        this.checkBingXAPIStatus();
        
        // Check BingX WebSocket status
        this.checkBingXWebSocketStatus();
        
        // Check monitoring status
        this.checkMonitoringStatus();
    }

    async checkDatabaseStatus() {
        try {
            const response = await fetch('/api/v1/health/database');
            const data = await response.json();
            
            if (response.ok && data.status === 'healthy') {
                this.updateModuleStatus('database', 'online', 'Connected');
            } else {
                this.updateModuleStatus('database', 'offline', data.message || 'Connection failed');
            }
        } catch (error) {
            this.updateModuleStatus('database', 'offline', 'Connection error');
        }
    }

    async checkBingXAPIStatus() {
        try {
            const response = await fetch('/api/v1/health/bingx-api');
            const data = await response.json();
            
            if (response.ok && data.status === 'healthy') {
                this.updateModuleStatus('bingx-api', 'online', 'API Connected');
            } else {
                this.updateModuleStatus('bingx-api', 'offline', data.message || 'API unavailable');
            }
        } catch (error) {
            this.updateModuleStatus('bingx-api', 'offline', 'API error');
        }
    }

    async checkBingXWebSocketStatus() {
        try {
            const response = await fetch('/api/v1/health/bingx-ws');
            const data = await response.json();
            
            if (response.ok && data.status === 'healthy') {
                this.updateModuleStatus('bingx-ws', 'online', 'WebSocket Connected');
            } else {
                this.updateModuleStatus('bingx-ws', 'offline', data.message || 'WebSocket disconnected');
            }
        } catch (error) {
            this.updateModuleStatus('bingx-ws', 'offline', 'WebSocket error');
        }
    }

    async checkMonitoringStatus() {
        try {
            const response = await fetch('/api/v1/health/monitoring');
            const data = await response.json();
            
            if (response.ok && data.status === 'healthy') {
                this.updateModuleStatus('monitoring', 'online', 'System healthy');
            } else {
                this.updateModuleStatus('monitoring', 'offline', data.message || 'System issues');
            }
        } catch (error) {
            this.updateModuleStatus('monitoring', 'offline', 'Monitoring error');
        }
    }

    updateStrategyStatus(data) {
        // Update strategy cards in dashboard and lists
        const strategyElements = document.querySelectorAll(`[data-strategy-id="${data.strategy_id}"]`);
        strategyElements.forEach(element => {
            const statusElement = element.querySelector('.strategy-status');
            if (statusElement) {
                statusElement.textContent = data.status;
                statusElement.className = `strategy-status status-${data.status}`;
            }
            
            // Update PnL if provided
            if (data.pnl !== undefined) {
                const pnlElement = element.querySelector('.strategy-pnl');
                if (pnlElement) {
                    pnlElement.textContent = formatCurrency(data.pnl);
                    pnlElement.className = `strategy-pnl ${data.pnl >= 0 ? 'positive' : 'negative'}`;
                }
            }
        });
    }

    updateOrderStatus(data) {
        // Update order status in tables and grids
        const orderElements = document.querySelectorAll(`[data-order-id="${data.order_id}"]`);
        orderElements.forEach(element => {
            if (data.buy_status) {
                const buyStatusElement = element.querySelector('.buy-status');
                if (buyStatusElement) {
                    buyStatusElement.textContent = data.buy_status;
                    buyStatusElement.className = `buy-status status-${data.buy_status}`;
                }
            }
            
            if (data.tp_status) {
                const tpStatusElement = element.querySelector('.tp-status');
                if (tpStatusElement) {
                    tpStatusElement.textContent = data.tp_status;
                    tpStatusElement.className = `tp-status status-${data.tp_status}`;
                }
            }
        });
    }

    handleFillUpdate(data) {
        // Show fill notification
        this.showNotification({
            type: 'info',
            title: 'Nowa Transakcja',
            message: `${data.side.toUpperCase()} ${data.qty} @ ${formatCurrency(data.price)}`,
            duration: 5000
        });

        // Update recent fills table if visible
        const fillsTable = document.querySelector('.fills-table tbody');
        if (fillsTable) {
            const newRow = this.createFillRow(data);
            fillsTable.insertBefore(newRow, fillsTable.firstChild);
            
            // Remove oldest row if too many
            const rows = fillsTable.querySelectorAll('tr');
            if (rows.length > 50) {
                fillsTable.removeChild(rows[rows.length - 1]);
            }
        }
    }

    updatePrices(data) {
        // Update price displays
        Object.entries(data.prices).forEach(([symbol, price]) => {
            const priceElements = document.querySelectorAll(`[data-symbol="${symbol}"] .current-price`);
            priceElements.forEach(element => {
                const oldPrice = parseFloat(element.textContent.replace(/[^0-9.-]/g, ''));
                element.textContent = formatCurrency(price);
                
                // Add price change animation
                if (oldPrice !== price) {
                    element.classList.add(price > oldPrice ? 'price-up' : 'price-down');
                    setTimeout(() => {
                        element.classList.remove('price-up', 'price-down');
                    }, 1000);
                }
            });
        });
    }

    updateBalance(data) {
        // Update balance displays
        const balanceElements = document.querySelectorAll('.balance-amount');
        balanceElements.forEach(element => {
            element.textContent = formatCurrency(data.balance);
        });
    }

    handleError(data) {
        console.error('WebSocket error:', data);
        this.showNotification({
            type: 'error',
            title: 'Błąd',
            message: data.message || 'Wystąpił nieoczekiwany błąd',
            duration: 10000
        });
    }

    showNotification(data) {
        if (window.showToast) {
            window.showToast(data.message, data.type, data.duration);
        }
    }

    showReconnectError() {
        if (window.showToast) {
            window.showToast(
                'Nie można połączyć się z serwerem. Sprawdź połączenie internetowe.',
                'error',
                0 // Persistent notification
            );
        }
    }

    createFillRow(data) {
        const row = document.createElement('tr');
        row.className = 'fill-row';
        row.innerHTML = `
            <td>${new Date(data.timestamp).toLocaleString('pl-PL')}</td>
            <td><span class="side-badge side-${data.side}">${data.side.toUpperCase()}</span></td>
            <td><span class="level-badge">#${data.level_index}</span></td>
            <td>${formatCurrency(data.price)}</td>
            <td>${data.qty}</td>
            <td>${formatCurrency(data.fee)}</td>
            <td class="${data.pnl >= 0 ? 'positive' : 'negative'}">${formatCurrency(data.pnl)}</td>
        `;
        return row;
    }



    disconnect() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
        }
        
        if (this.statusCheckInterval) {
            clearInterval(this.statusCheckInterval);
        }
        
        if (this.ws) {
            this.ws.close();
        }
        
        this.isConnected = false;
        this.subscribers.clear();
    }

    // Public API methods
    subscribeToStrategy(strategyId, callback) {
        this.subscribe(`strategy_${strategyId}`, callback);
    }

    unsubscribeFromStrategy(strategyId, callback) {
        this.unsubscribe(`strategy_${strategyId}`, callback);
    }

    subscribeToSymbol(symbol, callback) {
        this.subscribe(`price_${symbol}`, callback);
    }

    unsubscribeFromSymbol(symbol, callback) {
        this.unsubscribe(`price_${symbol}`, callback);
    }
}

// Utility functions
function formatCurrency(value) {
    if (value === null || value === undefined) return '$0.00';
    return `$${Math.abs(value).toFixed(2)}`;
}

// Global WebSocket manager instance
let wsManager;

// Global initialization function
function initializeWebSocket() {
    if (!wsManager) {
        wsManager = new WebSocketManager();
        window.wsManager = wsManager;
    }
    return wsManager;
}

document.addEventListener('DOMContentLoaded', () => {
    initializeWebSocket();
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (wsManager) {
        wsManager.disconnect();
    }
});

// Make classes and functions globally available
window.WebSocketManager = WebSocketManager;
window.initializeWebSocket = initializeWebSocket;