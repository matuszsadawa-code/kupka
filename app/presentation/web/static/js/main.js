/**
 * Grid Futures Trader - Main JavaScript
 * Handles UI interactions, WebSocket connections, and dynamic updates
 */

class GridTraderApp {
    constructor() {
        this.strategies = new Map();
        this.websocket = null;
        this.charts = new Map();
        this.components = {};
        this.api = new APIClient();
        this.wsManager = new WebSocketManager();
        this.ws = null;
        this.wsReconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        
        this.init();
    }

    init() {
        this.initializeComponents();
        this.initializeUI();
        this.setupEventListeners();
        this.setupHTMX();
        this.initializeWebSocket();
        this.setupMobileMenu();
        this.initializeAnimations();
        this.connectWebSocket();
        this.loadInitialData();
        this.setupResponsiveHandlers();
    }

    initializeComponents() {
        // Initialize global UI components
        this.components.toast = new ToastManager();
        this.components.modal = new ModalManager();
        this.components.loading = new LoadingManager();
        this.components.progress = new ProgressManager();
        this.components.dropdown = new DropdownManager();
        
        // Make components globally available
        window.showToast = this.components.toast.show.bind(this.components.toast);
        window.showModal = this.components.modal.show.bind(this.components.modal);
        window.hideModal = this.components.modal.hide.bind(this.components.modal);
        window.showLoading = this.components.loading.show.bind(this.components.loading);
        window.hideLoading = this.components.loading.hide.bind(this.components.loading);
    }

    initializeUI() {
        // Initialize UI components
    }

    setupHTMX() {
        // Setup HTMX configurations
        if (typeof htmx !== 'undefined') {
            // Configure HTMX
            htmx.config.globalViewTransitions = true;
            htmx.config.useTemplateFragments = true;
            
            // Setup HTMX event listeners
            document.body.addEventListener('htmx:beforeRequest', (e) => {
                this.components.loading.show();
            });
            
            document.body.addEventListener('htmx:afterRequest', (e) => {
                this.components.loading.hide();
                
                if (e.detail.xhr.status >= 400) {
                    this.components.toast.show('Błąd podczas ładowania danych', 'error');
                }
            });
            
            document.body.addEventListener('htmx:responseError', (e) => {
                this.components.toast.show('Błąd połączenia z serwerem', 'error');
            });
            
            document.body.addEventListener('htmx:afterSwap', (e) => {
                // Re-initialize components after content swap
                this.initializeNewContent(e.target);
            });
        }
    }

    connectWebSocket() {
        // Connect WebSocket using wsManager
        this.wsManager.connect();
        
        // Setup WebSocket event handlers
        this.wsManager.subscribe('strategy_update', (data) => {
            this.handleStrategyUpdate(data);
        });
        
        this.wsManager.subscribe('order_update', (data) => {
            this.handleOrderUpdate(data);
        });
        
        this.wsManager.subscribe('market_data', (data) => {
            this.handlePriceUpdate(data);
        });
        
        this.wsManager.subscribe('balance_update', (data) => {
            this.handleBalanceUpdate(data);
        });
    }

    loadInitialData() {
        // Load initial application data
        this.loadDashboardData();
        this.loadStrategies();
        this.loadExchangeInfo();
    }

    setupResponsiveHandlers() {
        // Setup responsive event handlers
        const mediaQuery = window.matchMedia('(max-width: 767px)');
        
        const handleMobileChange = (e) => {
            if (e.matches) {
                this.enableMobileMode();
            } else {
                this.disableMobileMode();
            }
        };
        
        mediaQuery.addListener(handleMobileChange);
        handleMobileChange(mediaQuery);
        
        // Handle orientation change
        window.addEventListener('orientationchange', () => {
            setTimeout(() => {
                this.handleOrientationChange();
            }, 100);
        });
        
        // Handle window resize
        let resizeTimeout;
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(() => {
                this.handleWindowResize();
            }, 250);
        });
    }

    enableMobileMode() {
        document.body.classList.add('mobile-mode');
        this.closeSidebar();
        this.adjustChartsForMobile();
    }

    disableMobileMode() {
        document.body.classList.remove('mobile-mode');
        this.openSidebar();
        this.adjustChartsForDesktop();
    }

    openSidebar() {
        const sidebar = document.querySelector('.sidebar');
        if (sidebar) {
            sidebar.classList.remove('closed');
            sidebar.classList.add('open');
        }
    }

    closeSidebar() {
        const sidebar = document.querySelector('.sidebar');
        if (sidebar) {
            sidebar.classList.remove('open');
            sidebar.classList.add('closed');
        }
    }

    handleOrientationChange() {
        // Recalculate chart dimensions
        this.charts.forEach(chart => {
            if (chart && chart.resize) {
                chart.resize();
            }
        });
    }

    handleWindowResize() {
        // Handle window resize
        this.charts.forEach(chart => {
            if (chart && chart.resize) {
                chart.resize();
            }
        });
    }

    initializeNewContent(container) {
        // Re-initialize components in new content
        this.components.dropdown.initializeDropdowns(container);
        this.initializeChartsInContainer(container);
        this.setupFormValidation(container);
    }

    // Data loading methods
    async loadDashboardData() {
        try {
            const response = await api.getOverviewStats();
            this.updateDashboardKPIs(response.data);
            
            const eventsResponse = await api.getEvents({ limit: 10 });
            this.updateRecentEvents(eventsResponse.data);
        } catch (error) {
            console.error('Error loading dashboard data:', error);
            this.components.toast.show('Błąd podczas ładowania danych dashboard', 'error');
        }
    }

    async loadStrategies() {
        try {
            const response = await api.getStrategies();
            this.updateStrategiesList(response.data);
        } catch (error) {
            console.error('Error loading strategies:', error);
            this.components.toast.show('Błąd podczas ładowania strategii', 'error');
        }
    }

    async loadExchangeInfo() {
        try {
            const response = await api.getSymbols();
            this.updateSymbolsList(response.data);
        } catch (error) {
            console.error('Error loading exchange info:', error);
        }
    }

    // WebSocket event handlers
    handleStrategyUpdate(data) {
        const { strategy_id, status, stats } = data;
        
        // Update strategy in local cache
        if (this.strategies.has(strategy_id)) {
            const strategy = this.strategies.get(strategy_id);
            Object.assign(strategy, { status, ...stats });
        }
        
        // Update UI
        this.updateStrategyCard(strategy_id, data);
        
        // Show notification for important status changes
        if (status === 'error') {
            this.components.toast.show(`Strategia ${data.name} napotkała błąd`, 'error');
        }
    }

    handleOrderUpdate(data) {
        const { strategy_id, order_id, status, side, price, qty } = data;
        
        // Update order status in UI
        this.updateOrderStatus(strategy_id, order_id, status);
        
        // Show notification for fills
        if (status === 'filled') {
            const message = `${side.toUpperCase()} zlecenie wypełnione: ${qty} @ ${price}`;
            this.components.toast.show(message, 'success');
        }
    }

    handlePriceUpdate(data) {
        const { symbol, price, change_24h } = data;
        
        // Update price displays
        this.updatePriceDisplays(symbol, price, change_24h);
        
        // Update charts if visible
        if (this.charts.has(symbol)) {
            this.updateChartPrice(symbol, price);
        }
    }

    handleBalanceUpdate(data) {
        const { available_balance, total_balance } = data;
        
        // Update balance displays
        this.updateBalanceDisplays(available_balance, total_balance);
    }

    handleMarketData(data) {
        // Update price displays for all symbols
        if (data && typeof data === 'object') {
            Object.keys(data).forEach(symbol => {
                const symbolData = data[symbol];
                if (symbolData && symbolData.price) {
                    this.updatePriceDisplays(symbol, symbolData.price, symbolData.change_24h || 0);
                }
            });
        }
    }

    // UI update methods
    updateDashboardKPIs(data) {
        // Update balance metrics
        if (data.balance) {
            const balanceElements = {
                'balance-usdt-current': data.balance.current,
                'balance-usdt-7d': data.balance['7d'],
                'balance-usdt-30d': data.balance['30d']
            };

            Object.entries(balanceElements).forEach(([id, value]) => {
                const element = document.getElementById(id);
                if (element && value !== undefined) {
                    element.textContent = NumberUtils.formatCurrency(value);
                }
            });
        }

        // Update other KPIs
        const kpiElements = {
            'profit-24h': data.profit_24h,
            'active-strategies': data.active_strategies,
            'active-buy-orders': data.active_buy_orders,
            'active-sell-orders': data.active_sell_orders
        };

        Object.entries(kpiElements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = this.formatValue(value, id);
            }
        });
    }

    updateStrategiesList(strategies) {
        // Ensure strategies is an array
        if (!Array.isArray(strategies)) {
            console.warn('Expected strategies to be an array, got:', typeof strategies);
            return;
        }
        
        strategies.forEach(strategy => {
            this.strategies.set(strategy.id, strategy);
        });
        
        // Update strategies grid if on strategies page
        const strategiesGrid = document.getElementById('strategies-grid');
        if (strategiesGrid) {
            this.renderStrategiesGrid(strategies);
        }
    }

    updateRecentEvents(events) {
        // Ensure events is an array
        if (!Array.isArray(events)) {
            console.warn('Expected events to be an array, got:', typeof events);
            return;
        }
        
        const eventsContainer = document.getElementById('recent-events');
        if (!eventsContainer) return;
        
        eventsContainer.innerHTML = events.map(event => `
            <div class="event-item p-3 border-b border-gray-700 last:border-b-0">
                <div class="flex justify-between items-start">
                    <div class="flex-1">
                        <p class="text-sm text-gray-300">${event.message || 'Brak wiadomości'}</p>
                        <p class="text-xs text-gray-500 mt-1">${event.timestamp || 'Brak daty'}</p>
                    </div>
                    <span class="text-xs px-2 py-1 rounded ${this.getEventTypeClass(event.type)}">
                        ${event.type || 'INFO'}
                    </span>
                </div>
            </div>
        `).join('');
    }

    getEventTypeClass(type) {
        switch(type) {
            case 'ERROR': return 'bg-red-500/20 text-red-400';
            case 'WARNING': return 'bg-yellow-500/20 text-yellow-400';
            case 'SUCCESS': return 'bg-green-500/20 text-green-400';
            default: return 'bg-blue-500/20 text-blue-400';
        }
    }

    updateSymbolsList(symbols) {
        const symbolSelect = document.getElementById('symbol-select');
        if (symbolSelect) {
            symbolSelect.innerHTML = symbols.map(symbol => 
                `<option value="${symbol.name}">${symbol.name}</option>`
            ).join('');
        }
    }

    updateStrategyCard(strategyId, data) {
        const card = document.querySelector(`[data-strategy-id="${strategyId}"]`);
        if (card) {
            // Update status indicator
            const statusElement = card.querySelector('.status-indicator');
            if (statusElement) {
                statusElement.className = `status-indicator status-${data.status}`;
                statusElement.textContent = this.getStatusText(data.status);
            }
            
            // Update stats
            const statsElements = card.querySelectorAll('[data-stat]');
            statsElements.forEach(element => {
                const stat = element.dataset.stat;
                if (data[stat] !== undefined) {
                    element.textContent = this.formatValue(data[stat], stat);
                }
            });
        }
    }

    updateOrderStatus(strategyId, orderId, status) {
        const orderRow = document.querySelector(`[data-order-id="${orderId}"]`);
        if (orderRow) {
            const statusCell = orderRow.querySelector('.order-status');
            if (statusCell) {
                statusCell.className = `order-status status-${status}`;
                statusCell.textContent = this.getStatusText(status);
            }
        }
    }

    updatePriceDisplays(symbol, price, change24h) {
        const priceElements = document.querySelectorAll(`[data-symbol="${symbol}"] .price`);
        priceElements.forEach(element => {
            element.textContent = NumberUtils.formatPrice(price);
        });
        
        const changeElements = document.querySelectorAll(`[data-symbol="${symbol}"] .change-24h`);
        changeElements.forEach(element => {
            element.textContent = NumberUtils.formatPercentage(change24h);
            element.className = `change-24h ${change24h >= 0 ? 'positive' : 'negative'}`;
        });
    }

    updateBalanceDisplays(available, total) {
        const availableElements = document.querySelectorAll('.available-balance');
        availableElements.forEach(element => {
            element.textContent = NumberUtils.formatCurrency(available);
        });
        
        const totalElements = document.querySelectorAll('.total-balance');
        totalElements.forEach(element => {
            element.textContent = NumberUtils.formatCurrency(total);
        });
    }

    // Utility methods
    formatValue(value, type) {
        if (value === undefined || value === null) {
            return '0';
        }
        
        switch (type) {
            case 'profit-24h':
                return NumberUtils.formatCurrency(value);
            case 'active-strategies':
            case 'active-buy-orders':
            case 'active-sell-orders':
                return value.toString();
            default:
                return value.toString();
        }
    }

    getStatusText(status) {
        const statusTexts = {
            'active': 'Aktywna',
            'paused': 'Wstrzymana',
            'stopped': 'Zatrzymana',
            'error': 'Błąd',
            'pending': 'Oczekuje',
            'filled': 'Wypełnione',
            'cancelled': 'Anulowane'
        };
        return statusTexts[status] || status;
    }

    adjustChartsForMobile() {
        this.charts.forEach(chart => {
            if (chart && chart.applyOptions) {
                chart.applyOptions({
                    layout: {
                        fontSize: 10
                    },
                    grid: {
                        vertLines: {
                            visible: false
                        }
                    }
                });
            }
        });
    }

    adjustChartsForDesktop() {
        this.charts.forEach(chart => {
            if (chart && chart.applyOptions) {
                chart.applyOptions({
                    layout: {
                        fontSize: 12
                    },
                    grid: {
                        vertLines: {
                            visible: true
                        }
                    }
                });
            }
        });
    }

    initializeChartsInContainer(container) {
        const chartContainers = container.querySelectorAll('[data-chart]');
        chartContainers.forEach(chartContainer => {
            const chartType = chartContainer.dataset.chart;
            this.initializeChart(chartContainer, chartType);
        });
    }

    setupFormValidation(container) {
        const forms = container.querySelectorAll('form[data-validate]');
        forms.forEach(form => {
            this.setupFormValidationForForm(form);
        });
    }

    setupFormValidationForForm(form) {
        const inputs = form.querySelectorAll('input, select, textarea');
        inputs.forEach(input => {
            input.addEventListener('blur', () => {
                this.validateField(input);
            });
            
            input.addEventListener('input', () => {
                this.clearFieldError(input);
            });
        });
        
        form.addEventListener('submit', (e) => {
            if (!this.validateForm(form)) {
                e.preventDefault();
            }
        });
    }

    validateField(field) {
        const value = field.value.trim();
        const rules = field.dataset.validate ? field.dataset.validate.split('|') : [];
        
        for (const rule of rules) {
            const [ruleName, ruleValue] = rule.split(':');
            
            if (!ValidationUtils.validate(value, ruleName, ruleValue)) {
                this.showFieldError(field, this.getValidationMessage(ruleName, ruleValue));
                return false;
            }
        }
        
        this.clearFieldError(field);
        return true;
    }

    validateForm(form) {
        const fields = form.querySelectorAll('input[data-validate], select[data-validate], textarea[data-validate]');
        let isValid = true;
        
        fields.forEach(field => {
            if (!this.validateField(field)) {
                isValid = false;
            }
        });
        
        return isValid;
    }

    showFieldError(field, message) {
        this.clearFieldError(field);
        
        const errorElement = document.createElement('div');
        errorElement.className = 'form-error';
        errorElement.textContent = message;
        
        field.parentNode.appendChild(errorElement);
        field.classList.add('error');
    }

    clearFieldError(field) {
        const errorElement = field.parentNode.querySelector('.form-error');
        if (errorElement) {
            errorElement.remove();
        }
        field.classList.remove('error');
    }

    getValidationMessage(rule, value) {
        const messages = {
            'required': 'To pole jest wymagane',
            'min': `Minimalna wartość to ${value}`,
            'max': `Maksymalna wartość to ${value}`,
            'email': 'Wprowadź poprawny adres email',
            'numeric': 'Wprowadź liczbę',
            'positive': 'Wartość musi być dodatnia'
        };
        return messages[rule] || 'Niepoprawna wartość';
    }

    setupEventListeners() {
        // Navigation
        document.addEventListener('DOMContentLoaded', () => {
            this.highlightActiveNavItem();
        });

        // Form submissions
        document.addEventListener('submit', (e) => {
            if (e.target.classList.contains('strategy-form')) {
                this.handleStrategyForm(e);
            }
        });

        // Button clicks
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('btn-calculate-grid')) {
                this.calculateGrid(e);
            } else if (e.target.classList.contains('btn-start-strategy')) {
                this.startStrategy(e);
            } else if (e.target.classList.contains('btn-stop-strategy')) {
                this.stopStrategy(e);
            } else if (e.target.classList.contains('btn-delete-strategy')) {
                this.deleteStrategy(e);
            }
        });

        // Real-time updates
        setInterval(() => {
            this.updateDashboardData();
        }, 30000); // Update every 30 seconds
    }

    setupMobileMenu() {
        const menuToggle = document.querySelector('.menu-toggle');
        const sidebar = document.querySelector('.sidebar');
        
        if (menuToggle && sidebar) {
            menuToggle.addEventListener('click', () => {
                sidebar.classList.toggle('open');
            });
        }

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', (e) => {
            if (window.innerWidth <= 1024) {
                if (!sidebar.contains(e.target) && !menuToggle.contains(e.target)) {
                    sidebar.classList.remove('open');
                }
            }
        });
    }

    initializeAnimations() {
        // Animate cards on scroll
        const observerOptions = {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        };

        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-fade-in');
                }
            });
        }, observerOptions);

        document.querySelectorAll('.card, .kpi-card').forEach(card => {
            observer.observe(card);
        });
    }

    highlightActiveNavItem() {
        const currentPath = window.location.pathname;
        const navLinks = document.querySelectorAll('.nav-link');
        
        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href') === currentPath) {
                link.classList.add('active');
            }
        });
    }

    // WebSocket Management
    initializeWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/stream`;
        
        try {
            this.ws = new WebSocket(wsUrl);
            
            this.ws.onopen = () => {
                console.log('WebSocket connected');
                this.wsReconnectAttempts = 0;
                this.showNotification('Connected to live updates', 'success');
            };
            
            this.ws.onmessage = (event) => {
                this.handleWebSocketMessage(JSON.parse(event.data));
            };
            
            this.ws.onclose = () => {
                console.log('WebSocket disconnected');
                this.reconnectWebSocket();
            };
            
            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
            };
        } catch (error) {
            console.error('Failed to initialize WebSocket:', error);
        }
    }

    reconnectWebSocket() {
        if (this.wsReconnectAttempts < this.maxReconnectAttempts) {
            this.wsReconnectAttempts++;
            setTimeout(() => {
                console.log(`Attempting to reconnect WebSocket (${this.wsReconnectAttempts}/${this.maxReconnectAttempts})`);
                this.initializeWebSocket();
            }, this.reconnectDelay * this.wsReconnectAttempts);
        } else {
            this.showNotification('Lost connection to live updates', 'warning');
        }
    }

    handleWebSocketMessage(data) {
        // Add null checks for data and data.payload
        if (!data || !data.type) {
            console.warn('handleWebSocketMessage called with invalid data:', data);
            return;
        }

        switch (data.type) {
            case 'strategy_update':
                if (data.payload) {
                    this.updateStrategyStatus(data.payload);
                } else {
                    console.warn('strategy_update message missing payload:', data);
                }
                break;
            case 'fill_event':
                if (data.payload) {
                    this.handleFillEvent(data.payload);
                } else {
                    console.warn('fill_event message missing payload:', data);
                }
                break;
            case 'balance_update':
                if (data.payload) {
                    this.updateBalance(data.payload);
                } else {
                    console.warn('balance_update message missing payload:', data);
                }
                break;
            case 'market_data':
                if (data.data) {
                    this.handleMarketData(data.data);
                } else {
                    console.warn('market_data message missing data:', data);
                }
                break;
            case 'notification':
                if (data.payload && data.payload.message && data.payload.type) {
                    this.showNotification(data.payload.message, data.payload.type);
                } else {
                    console.warn('notification message missing required payload fields:', data);
                }
                break;
            case 'connection':
                console.log('WebSocket connection status:', data.status);
                break;
            case 'heartbeat':
                // Heartbeat received, connection is alive
                break;
            default:
                console.log('Unknown WebSocket message type:', data.type);
        }
    }

    // Strategy Management
    async calculateGrid(event) {
        event.preventDefault();
        const form = event.target.closest('form');
        const formData = new FormData(form);
        
        const params = {
            symbol: formData.get('symbol'),
            peak_price: parseFloat(formData.get('peak_price')),
            capital_usdt: parseFloat(formData.get('capital_usdt')),
            step_pct: parseFloat(formData.get('step_pct')),
            range_pct: parseFloat(formData.get('range_pct')),
            tp_pct: parseFloat(formData.get('tp_pct'))
        };

        try {
            this.showLoading(event.target);
            
            const result = await api.calculateGrid(params);
            
            this.displayGridCalculation(result);
            this.updateTradingViewChart(params.symbol, result.levels);
        } catch (error) {
            console.error('Grid calculation error:', error);
            this.showNotification('Failed to calculate grid', 'error');
        } finally {
            this.hideLoading(event.target);
        }
    }

    displayGridCalculation(result) {
        const container = document.getElementById('grid-calculation-result');
        if (!container) return;

        const html = `
            <div class="card">
                <div class="card-header">
                    <h3 class="card-title">Grid Calculation Result</h3>
                    <div class="text-sm text-secondary">
                        ${result.levels.length} levels • Total: $${result.total_allocated.toFixed(2)}
                    </div>
                </div>
                <div class="table-container">
                    <table class="table">
                        <thead>
                            <tr>
                                <th>Level</th>
                                <th>Price</th>
                                <th>Quantity</th>
                                <th>Allocated</th>
                                <th>TP Price</th>
                                <th>Expected Profit</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${result.levels.map(level => `
                                <tr>
                                    <td>${level.level_index}</td>
                                    <td>$${level.level_price.toFixed(4)}</td>
                                    <td>${level.quantity.toFixed(6)}</td>
                                    <td>$${level.allocated_usdt.toFixed(2)}</td>
                                    <td>$${level.tp_price.toFixed(4)}</td>
                                    <td class="text-success">$${level.tp_profit.toFixed(2)}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        `;
        
        container.innerHTML = html;
        container.classList.add('animate-fade-in');
    }

    async startStrategy(event) {
        const strategyId = event.target.dataset.strategyId;
        
        try {
            this.showLoading(event.target);
            
            const response = await api.activateStrategy(strategyId);

            if (response.ok) {
                this.showNotification('Strategy started successfully', 'success');
                this.updateStrategyButton(event.target, 'running');
            } else {
                const error = await response.json();
                this.showNotification(error.detail || 'Failed to start strategy', 'error');
            }
        } catch (error) {
            console.error('Start strategy error:', error);
            this.showNotification('Failed to start strategy', 'error');
        } finally {
            this.hideLoading(event.target);
        }
    }

    async stopStrategy(event) {
        const strategyId = event.target.dataset.strategyId;
        
        if (!confirm('Are you sure you want to stop this strategy?')) {
            return;
        }

        try {
            this.showLoading(event.target);
            
            const response = await api.pauseStrategy(strategyId);

            if (response.ok) {
                this.showNotification('Strategy stopped successfully', 'success');
                this.updateStrategyButton(event.target, 'stopped');
            } else {
                const error = await response.json();
                this.showNotification(error.detail || 'Failed to stop strategy', 'error');
            }
        } catch (error) {
            console.error('Stop strategy error:', error);
            this.showNotification('Failed to stop strategy', 'error');
        } finally {
            this.hideLoading(event.target);
        }
    }

    async deleteStrategy(event) {
        const strategyId = event.target.dataset.strategyId;
        
        if (!confirm('Are you sure you want to delete this strategy? This action cannot be undone.')) {
            return;
        }

        try {
            this.showLoading(event.target);
            
            const response = await api.deleteStrategy(strategyId);

            if (response.ok) {
                this.showNotification('Strategy deleted successfully', 'success');
                // Remove the strategy row from the table
                const row = event.target.closest('tr');
                if (row) {
                    row.remove();
                }
            } else {
                const error = await response.json();
                this.showNotification(error.detail || 'Failed to delete strategy', 'error');
            }
        } catch (error) {
            console.error('Delete strategy error:', error);
            this.showNotification('Failed to delete strategy', 'error');
        } finally {
            this.hideLoading(event.target);
        }
    }

    // UI Updates
    updateStrategyStatus(data) {
        // Add null checks and ensure strategy_id exists
        if (!data || !data.strategy_id) {
            console.warn('updateStrategyStatus called with invalid data:', data);
            return;
        }
        
        const statusElement = document.querySelector(`[data-strategy-id="${data.strategy_id}"] .strategy-status`);
        if (statusElement) {
            statusElement.textContent = data.status;
            statusElement.className = `badge badge-${this.getStatusBadgeClass(data.status)}`;
        }
    }

    updateStrategyButton(button, status) {
        const container = button.parentElement;
        
        if (status === 'running') {
            button.textContent = 'Stop';
            button.className = 'btn btn-danger btn-sm btn-stop-strategy';
        } else {
            button.textContent = 'Start';
            button.className = 'btn btn-primary btn-sm btn-start-strategy';
        }
    }

    getStatusBadgeClass(status) {
        const statusMap = {
            'active': 'success',
            'paused': 'warning',
            'stopped': 'danger',
            'draft': 'info'
        };
        return statusMap[status] || 'info';
    }

    handleFillEvent(data) {
        this.showNotification(`Fill: ${data.side.toUpperCase()} ${data.qty} ${data.symbol} @ $${data.price}`, 'info');
        this.updateDashboardData();
    }

    updateBalance(data) {
        const balanceElement = document.querySelector('.balance-amount');
        if (balanceElement) {
            balanceElement.textContent = `$${data.balance.toFixed(2)}`;
        }
    }

    async updateDashboardData() {
        try {
            const response = await api.getOverviewStats();
            this.updateKPICards(response.data);
        } catch (error) {
            console.error('Failed to update dashboard data:', error);
        }
    }

    updateKPICards(data) {
        // Update balance metrics
        if (data.balance) {
            const balanceElements = {
                'balance-usdt-current': data.balance.current,
                'balance-usdt-7d': data.balance['7d'],
                'balance-usdt-30d': data.balance['30d']
            };

            Object.entries(balanceElements).forEach(([id, value]) => {
                const element = document.getElementById(id);
                if (element && value !== undefined) {
                    element.textContent = NumberUtils.formatCurrency(value);
                }
            });
        }

        // Update other KPIs
        const updates = {
            'profit-24h': data.profit_24h,
            'active-strategies': data.active_strategies,
            'active-buy-orders': data.active_buy_orders,
            'active-sell-orders': data.active_sell_orders
        };

        Object.entries(updates).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = typeof value === 'number' ? 
                    (id.includes('profit') ? `$${value.toFixed(2)}` : value.toString()) : 
                    value;
            }
        });
    }

    // TradingView Integration
    updateTradingViewChart(symbol, levels) {
        // This would integrate with TradingView widget to show grid levels
        console.log('Updating TradingView chart for', symbol, 'with levels:', levels);
        
        // Implementation would depend on TradingView widget API
        // For now, we'll just log the data
    }

    // Utility Functions
    showLoading(button) {
        button.disabled = true;
        button.dataset.originalText = button.textContent;
        button.innerHTML = '<span class="loading-spinner"></span> Loading...';
    }

    hideLoading(button) {
        button.disabled = false;
        button.textContent = button.dataset.originalText;
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <span class="notification-message">${message}</span>
                <button class="notification-close">&times;</button>
            </div>
        `;

        document.body.appendChild(notification);

        // Auto remove after 5 seconds
        setTimeout(() => {
            notification.remove();
        }, 5000);

        // Manual close
        notification.querySelector('.notification-close').addEventListener('click', () => {
            notification.remove();
        });
    }

    // Form Validation
    validateStrategyForm(formData) {
        const errors = [];
        
        const peakPrice = parseFloat(formData.get('peak_price'));
        const capital = parseFloat(formData.get('capital_usdt'));
        const stepPct = parseFloat(formData.get('step_pct'));
        const rangePct = parseFloat(formData.get('range_pct'));
        const tpPct = parseFloat(formData.get('tp_pct'));

        if (!peakPrice || peakPrice <= 0) {
            errors.push('Peak price must be greater than 0');
        }

        if (!capital || capital <= 0) {
            errors.push('Capital must be greater than 0');
        }

        if (!stepPct || stepPct <= 0 || stepPct > 50) {
            errors.push('Step percentage must be between 0 and 50');
        }

        if (!rangePct || rangePct <= 0 || rangePct > 90) {
            errors.push('Range percentage must be between 0 and 90');
        }

        if (rangePct <= stepPct) {
            errors.push('Range percentage must be greater than step percentage');
        }

        if (!tpPct || tpPct <= 0 || tpPct > 20) {
            errors.push('Take profit percentage must be between 0 and 20');
        }

        return errors;
    }
}

// Initialize the application
document.addEventListener('DOMContentLoaded', () => {
    window.gridTraderApp = new GridTraderApp();
});

// Global function to load initial data
function loadInitialData() {
    if (window.gridTraderApp) {
        window.gridTraderApp.loadInitialData();
    } else {
        console.warn('GridTraderApp not initialized yet');
    }
}

// Export global functions
window.loadInitialData = loadInitialData;

// Add notification styles
const notificationStyles = `
    .notification {
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 1000;
        max-width: 400px;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
        backdrop-filter: blur(10px);
        animation: slideInRight 0.3s ease-out;
    }

    .notification-info {
        background: rgba(59, 130, 246, 0.9);
        border-left: 4px solid #3b82f6;
    }

    .notification-success {
        background: rgba(16, 185, 129, 0.9);
        border-left: 4px solid #10b981;
    }

    .notification-warning {
        background: rgba(245, 158, 11, 0.9);
        border-left: 4px solid #f59e0b;
    }

    .notification-error {
        background: rgba(239, 68, 68, 0.9);
        border-left: 4px solid #ef4444;
    }

    .notification-content {
        display: flex;
        justify-content: space-between;
        align-items: center;
        color: white;
    }

    .notification-close {
        background: none;
        border: none;
        color: white;
        font-size: 1.2rem;
        cursor: pointer;
        margin-left: 1rem;
    }

    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }

    .loading-spinner {
        display: inline-block;
        width: 12px;
        height: 12px;
        border: 2px solid rgba(255, 255, 255, 0.3);
        border-radius: 50%;
        border-top-color: white;
        animation: spin 1s ease-in-out infinite;
    }

    @keyframes spin {
        to { transform: rotate(360deg); }
    }
`;

// Inject notification styles
const styleSheet = document.createElement('style');
styleSheet.textContent = notificationStyles;
document.head.appendChild(styleSheet);