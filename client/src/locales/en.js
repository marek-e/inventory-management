export default {
  // Navigation
  nav: {
    overview: 'Overview',
    inventory: 'Inventory',
    orders: 'Orders',
    finance: 'Finance',
    demandForecast: 'Demand Forecast',
    reports: 'Reports',
    restocking: 'Restocking',
    companyName: 'Catalyst Components',
    subtitle: 'Inventory Management System',
    mainLabel: 'Main',
    skipToContent: 'Skip to main content'
  },

  // Reports
  reports: {
    title: 'Performance Reports',
    description: 'View quarterly performance metrics and monthly trends',
    quarterLabel: 'Q{quarter} {year}',
    quarterly: {
      title: 'Quarterly Performance',
      quarter: 'Quarter',
      totalOrders: 'Total Orders',
      totalRevenue: 'Total Revenue',
      avgOrderValue: 'Avg Order Value',
      fulfillmentRate: 'Fulfillment Rate'
    },
    monthlyTrend: {
      title: 'Monthly Revenue Trend',
      chartLabel: 'Monthly revenue. {summary}'
    },
    monthOverMonth: {
      title: 'Month-over-Month Analysis',
      month: 'Month',
      orders: 'Orders',
      revenue: 'Revenue',
      change: 'Change',
      growthRate: 'Growth Rate'
    },
    summary: {
      totalRevenue: 'Total Revenue',
      avgMonthlyRevenue: 'Avg Monthly Revenue',
      totalOrders: 'Total Orders',
      bestQuarter: 'Best Performing Quarter'
    }
  },

  // App shell
  layout: {
    collapseSidebar: 'Collapse sidebar',
    expandSidebar: 'Expand sidebar',
    openMenu: 'Open menu',
    closeMenu: 'Close menu',
    mainNavigation: 'Main navigation'
  },

  // Theme
  theme: {
    label: 'Theme',
    light: 'Light',
    dark: 'Dark',
    system: 'System',
    current: 'Theme: {theme}'
  },

  // Dashboard
  dashboard: {
    title: 'Overview',
    loadError: 'Could not load the overview.',
    updating: 'Updating…',
    listSeparator: ', ',
    kpi: {
      title: 'Key Performance Indicators',
      inventoryTurnover: 'Inventory Turnover Rate',
      ordersFulfilled: 'Orders Fulfilled',
      orderFillRate: 'Order Fill Rate',
      revenue: 'Revenue (Orders)',
      revenueYTD: 'Revenue (Orders) YTD',
      revenueMTD: 'Revenue (Orders) MTD',
      avgProcessingTime: 'Avg Processing Time (Days)',
      goal: 'Goal'
    },
    summary: {
      title: 'Summary'
    },
    orderHealth: {
      title: 'Order Health',
      totalOrders: 'Total Orders',
      revenue: 'Revenue',
      avgOrderValue: 'Avg Order Value',
      onTimeRate: 'On-Time Rate',
      avgFulfillmentDays: 'Avg Fulfillment (Days)',
      total: 'Total',
      chartLabel: 'Order status breakdown, {total} orders in total: {parts}'
    },
    ordersByMonth: {
      title: 'Orders by Month'
    },
    inventoryValue: {
      title: 'Inventory Value by Category'
    },
    inventoryShortages: {
      title: 'Inventory Shortages',
      noShortages: 'No inventory shortages - all orders can be fulfilled!',
      noData: 'No inventory data for selected filters',
      orderId: 'Order ID',
      sku: 'SKU',
      itemName: 'Item Name',
      quantityNeeded: 'Quantity Needed',
      quantityAvailable: 'Quantity Available',
      shortage: 'Shortage',
      daysDelayed: 'Days Delayed',
      priority: 'Priority',
      unitsShort: 'units short',
      days: 'days',
      actions: 'Actions',
      createPO: 'Create PO',
      viewPO: 'View PO',
      createPOFor: 'Create PO for order {id}',
      viewPOFor: 'View PO for order {id}',
      viewDetails: 'View shortage details for order {id}'
    },
    topProducts: {
      title: 'Top Products by Revenue',
      sku: 'SKU',
      product: 'Product',
      category: 'Category',
      warehouse: 'Warehouse',
      stockStatus: 'Stock Status',
      revenue: 'Revenue',
      unitsOrdered: 'Units Ordered',
      firstOrder: 'First Order',
      inStock: 'In Stock',
      lowStock: 'Low Stock',
      unknown: 'Unknown',
      viewDetails: 'View details for {name}'
    }
  },

  // Inventory
  inventory: {
    title: 'Inventory',
    description: 'Track and manage all inventory items',
    stockLevels: 'Stock Levels',
    skus: 'SKUs',
    searchPlaceholder: 'Search by item name or SKU...',
    searchLabel: 'Search inventory items',
    clearSearch: 'Clear search',
    viewDetails: 'View details for {name}',
    empty: 'No items match the current filters',
    totalItems: 'Total Items',
    totalValue: 'Total Value',
    lowStockItems: 'Low Stock Items',
    warehouses: 'Warehouses',
    table: {
      sku: 'SKU',
      itemName: 'Item Name',
      name: 'Name',
      category: 'Category',
      warehouse: 'Warehouse',
      quantity: 'Quantity',
      quantityOnHand: 'Quantity on Hand',
      reorderPoint: 'Reorder Point',
      unitCost: 'Unit Cost',
      unitPrice: 'Unit Price',
      totalValue: 'Total Value',
      location: 'Location',
      status: 'Status'
    }
  },

  // Orders
  orders: {
    title: 'Orders',
    description: 'View and manage customer orders',
    allOrders: 'All Orders',
    empty: 'No orders match the current filters',
    pagination: 'Orders pages',
    submittedOrders: {
      title: 'Submitted Orders',
      orderNumber: 'Order Number',
      items: 'Items',
      submittedDate: 'Submitted',
      leadTime: 'Lead Time',
      expectedDelivery: 'Expected Delivery',
      totalCost: 'Total Cost',
      status: 'Status',
      statusSubmitted: 'Submitted',
      leadTimeDays: '{days} days',
      empty: 'No submitted restocking orders yet',
      loadError: 'Failed to load submitted orders.'
    },
    totalOrders: 'Total Orders',
    totalRevenue: 'Total Revenue',
    avgOrderValue: 'Avg Order Value',
    onTimeDelivery: 'On-Time Delivery',
    itemsCount: '{count} items',
    itemsCount_one: '{count} item',
    quantity: 'Qty',
    table: {
      orderNumber: 'Order Number',
      orderId: 'Order ID',
      orderDate: 'Order Date',
      date: 'Date',
      customer: 'Customer',
      category: 'Category',
      warehouse: 'Warehouse',
      items: 'Items',
      value: 'Value',
      totalValue: 'Total Value',
      status: 'Status',
      expectedDelivery: 'Expected Delivery',
      actualDelivery: 'Actual Delivery'
    }
  },

  // Restocking
  restocking: {
    title: 'Restocking',
    description: 'Allocate a budget to restock items with the highest demand gaps',
    budget: 'Budget',
    allocated: 'Allocated',
    remaining: 'Remaining',
    itemsRecommended: 'Items Recommended',
    budgetTitle: 'Restocking Budget',
    budgetLabel: 'Budget',
    recommendations: 'Recommendations',
    table: {
      sku: 'SKU',
      item: 'Item',
      trend: 'Trend',
      demandGap: 'Demand Gap',
      quantity: 'Recommended Qty',
      unitCost: 'Unit Cost',
      lineTotal: 'Line Total',
      leadTime: 'Lead Time'
    },
    partial: 'Partial',
    leadTimeDays: '{days} days',
    empty: 'No items fit within the selected budget',
    placeOrder: 'Place Order',
    placingOrder: 'Placing order...',
    orderPlaced: 'Order {orderNumber} submitted successfully.',
    viewInOrders: 'View in Orders',
    loadError: 'Failed to load recommendations.',
    orderError: 'Failed to place the order.',
    outOfDate: 'Recommendations are out of date for this budget. Adjust the budget and try again.'
  },

  // Finance/Spending
  finance: {
    viewCostBreakdown: 'View cost breakdown: {month}',
    title: 'Finance Dashboard',
    description: 'Track revenue, costs, and financial performance',
    totalRevenue: 'Total Revenue',
    totalCosts: 'Total Costs',
    netProfit: 'Net Profit',
    avgOrderValue: 'Avg Order Value',
    fromOrders: 'From {count} orders',
    costBreakdown: 'Procurement + Operational + Labor + Overhead',
    margin: 'margin',
    perOrderRevenue: 'Per order revenue',
    revenueVsCosts: {
      title: 'Monthly Revenue vs Costs',
      revenue: 'Revenue',
      costs: 'Total Costs'
    },
    monthlyCostFlow: {
      title: 'Monthly Cost Flow',
      procurement: 'Procurement',
      operational: 'Operational',
      labor: 'Labor',
      overhead: 'Overhead'
    },
    categorySpending: {
      title: 'Spending by Category',
      ofTotal: 'of total'
    },
    transactions: {
      title: 'Recent Transactions',
      id: 'ID',
      description: 'Description',
      vendor: 'Vendor',
      date: 'Date',
      amount: 'Amount',
      category: 'Category',
      type: 'Type',
      warehouse: 'Warehouse',
      detailTitle: 'Transaction {id}',
      viewDetails: 'View details of transaction {id}',
      empty: 'No transactions in this period.'
    },
    valueLabel: '{label}: {value}',
    chartRevenueSummary: 'Monthly revenue and total costs. {summary}',
    chartRevenueMonth: '{month}: revenue {revenue}, costs {costs}',
    chartCostSummary: 'Monthly costs by type. Select a month to see its breakdown.',
    chartCostMonth: '{month}: total {total} ({breakdown}). Show breakdown',
    changeVsPrevious: 'change vs previous period',
    transactionTypes: {
      purchase: 'Purchase',
      operational: 'Operational',
      overhead: 'Overhead'
    },
    transactionCategories: {
      operational: 'Operational',
      labor: 'Labor',
      overhead: 'Overhead',
      widgets: 'Widgets'
    }
  },

  // Demand Forecast
  demand: {
    title: 'Demand Forecast',
    description: 'Analyze demand trends and forecasts',
    increasingDemand: 'Increasing Demand',
    stableDemand: 'Stable Demand',
    decreasingDemand: 'Decreasing Demand',
    itemsCount: '{count} items',
    itemsCount_one: '{count} item',
    more: 'more...',
    moreCount: '+{count} more',
    empty: 'No forecasts match the current filters',
    periodNextDays: 'Next {count} days',
    periodNextDays_one: 'Next day',
    periodNextMonths: 'Next {count} months',
    periodNextMonths_one: 'Next month',
    demandForecasts: 'Demand Forecasts',
    table: {
      sku: 'SKU',
      itemName: 'Item Name',
      currentDemand: 'Current Demand',
      forecastedDemand: 'Forecasted Demand',
      change: 'Change',
      trend: 'Trend',
      period: 'Period'
    }
  },

  // Filters
  filters: {
    timePeriod: 'Time Period',
    location: 'Location',
    category: 'Category',
    orderStatus: 'Order Status',
    all: 'All',
    allMonths: 'All Months',
    title: 'Filters',
    reset: 'Reset filters'
  },

  // Statuses
  status: {
    delivered: 'Delivered',
    shipped: 'Shipped',
    processing: 'Processing',
    backordered: 'Backordered',
    inStock: 'In Stock',
    lowStock: 'Low Stock',
    adequate: 'Adequate'
  },

  // Trends
  trends: {
    increasing: 'increasing',
    stable: 'stable',
    decreasing: 'decreasing'
  },

  // Priority
  priority: {
    high: 'High',
    medium: 'Medium',
    low: 'Low'
  },

  // Categories
  categories: {
    circuitBoards: 'Circuit Boards',
    sensors: 'Sensors',
    actuators: 'Actuators',
    controllers: 'Controllers',
    powerSupplies: 'Power Supplies'
  },

  // Spending Categories
  spendingCategories: {
    rawMaterials: 'Raw Materials',
    components: 'Components',
    equipment: 'Equipment',
    consumables: 'Consumables'
  },

  // Warehouses
  warehouses: {
    sanFrancisco: 'San Francisco',
    london: 'London',
    tokyo: 'Tokyo'
  },

  // Months
  months: {
    jan: 'Jan',
    feb: 'Feb',
    mar: 'Mar',
    apr: 'Apr',
    may: 'May',
    jun: 'Jun',
    jul: 'Jul',
    aug: 'Aug',
    sep: 'Sep',
    oct: 'Oct',
    nov: 'Nov',
    dec: 'Dec',
    january: 'January',
    february: 'February',
    march: 'March',
    april: 'April',
    june: 'June',
    july: 'July',
    august: 'August',
    september: 'September',
    october: 'October',
    november: 'November',
    december: 'December'
  },

  // Profile Menu
  profile: {
    profileDetails: 'Profile Details',
    myTasks: 'My Tasks',
    logout: 'Logout',
    buttonLabel: 'Account menu: {name}',
    menuLabel: 'Account',
    pendingTasks: '{count} pending tasks',
    pendingTasks_one: '1 pending task',
    logoutNotice: 'Logout is not available in this demo. A real app would end the session and return to the sign-in page.'
  },

  // Profile Details Modal
  profileDetails: {
    title: 'Profile Details',
    email: 'Email',
    department: 'Department',
    location: 'Location',
    phone: 'Phone',
    joinDate: 'Join Date',
    employeeId: 'Employee ID',
    close: 'Close'
  },

  // Tasks Modal
  tasks: {
    title: 'My Tasks',
    taskTitle: 'Task Title',
    taskTitlePlaceholder: 'Enter task title...',
    priority: 'Priority',
    dueDate: 'Due Date',
    addTask: 'Add Task',
    noTasks: 'No tasks yet. Add your first task above!',
    titleLength: '{count}/{max} characters',
    adding: 'Adding...',
    listLabel: 'Task list',
    delete: 'Delete task',
    deleteTask: 'Delete task: {title}',
    due: {
      today: 'today',
      tomorrow: 'tomorrow',
      yesterday: 'yesterday',
      daysAgo: '{count} days ago',
      inDays: 'in {count} days'
    },
    status: {
      completed: 'Completed',
      overdue: 'Overdue',
      dueSoon: 'Due Soon',
      upcoming: 'Upcoming'
    }
  },

  // Language
  language: {
    english: 'English',
    japanese: 'Japanese',
    selectLanguage: 'Select Language',
    buttonLabel: 'Language: {name}'
  },

  // Purchase orders
  purchaseOrder: {
    createTitle: 'Create Purchase Order',
    viewTitle: 'Purchase Order',
    sku: 'SKU',
    shortfall: 'Shortfall',
    units: '{count} units',
    supplierName: 'Supplier Name',
    quantity: 'Quantity',
    unitCost: 'Unit Cost (USD)',
    expectedDelivery: 'Expected Delivery Date',
    notes: 'Notes',
    notesPlaceholder: 'Optional notes for the supplier',
    submit: 'Create Purchase Order',
    submitting: 'Creating...',
    createFailed: 'Failed to create purchase order',
    loadFailed: 'Failed to load purchase order',
    poId: 'PO ID',
    totalCost: 'Total Cost',
    status: 'Status',
    createdDate: 'Created',
    noNotes: 'None',
    units_one: '{count} unit',
    createdMessage: 'Purchase order {id} was created.',
    done: 'Done',
    discardPrompt: 'Discard this purchase order? Your entries will be lost.',
    keepEditing: 'Keep editing',
    discard: 'Discard',
    notesCount: '{count}/{max} characters',
    statuses: {
      pending: 'Pending',
      ordered: 'Ordered',
      received: 'Received',
      cancelled: 'Cancelled'
    },
    validation: {
      supplierRequired: 'Enter a supplier name.',
      supplierTooLong: 'Supplier name must be {max} characters or fewer.',
      quantityRange: 'Enter a whole number from {min} to {max}.',
      unitCostPositive: 'Enter a unit cost greater than 0.',
      unitCostMax: 'Unit cost cannot exceed {max}.',
      dateRequired: 'Choose an expected delivery date.',
      datePast: 'The expected delivery date cannot be in the past.',
      notesTooLong: 'Notes must be {max} characters or fewer.'
    }
  },
  modals: {
    location: 'Location',
    units: '{count} units',
    units_one: '{count} unit',
    days: '{count} days',
    days_one: '{count} day',
    skuLabel: 'SKU: {sku}',
    status: 'Status',
    category: 'Category',
    warehouse: 'Warehouse',
    reorderPoint: 'Reorder Point',
    outOfStock: 'Out of Stock',
    unknown: 'Unknown',
    backlog: {
      title: 'Inventory Shortage Details',
      priorityBadge: '{priority} priority',
      shortageAmount: 'Shortage Amount',
      daysDelayed: 'Days Delayed',
      orderId: 'Order ID',
      itemSku: 'Item SKU',
      quantityNeeded: 'Quantity Needed',
      quantityAvailable: 'Quantity Available',
      expectedDate: 'Expected Date'
    },
    cost: {
      title: '{month} Cost Breakdown',
      totalCosts: 'Total Costs',
      procurement: 'Procurement',
      operational: 'Operational',
      labor: 'Labor',
      overhead: 'Overhead',
      percentOfTotal: '{percent}% of total'
    },
    inventory: {
      title: 'Inventory Item Details',
      quantityOnHand: 'Quantity on Hand',
      stockLevel: 'Stock Level',
      vsReorderPoint: 'vs. reorder point',
      unitsRemaining: 'Units Above Reorder Point',
      unitCost: 'Unit Cost',
      totalValue: 'Total Value'
    },
    product: {
      title: 'Product Details',
      unitsOrdered: 'Units Ordered',
      totalRevenue: 'Total Revenue',
      currentStock: 'Current Stock',
      firstOrderDate: 'First Order Date',
      stockStatus: 'Stock Status'
    }
  },

  // Common
  common: {
    loading: 'Loading...',
    error: 'Error',
    noData: 'No data available',
    viewDetails: 'View Details',
    close: 'Close',
    save: 'Save',
    cancel: 'Cancel',
    search: 'Search',
    filter: 'Filter',
    export: 'Export',
    items: 'items',
    retry: 'Retry',
    notAvailable: 'N/A',
    previous: 'Previous',
    next: 'Next',
    pageOf: 'Page {page} of {total}',
    showingRange: 'Showing {from}–{to} of {total}'
  },

  errors: {
    network: 'Cannot reach the server. Check your connection and try again.',
    server: 'The server ran into a problem. Please try again.',
    validation: 'Some values are not valid: {detail}',
    notFound: 'The requested item was not found.',
    unauthorized: 'You are not authorized to do this.',
    tooLarge: 'The request is too large.',
    conflict: 'This action conflicts with the current state: {detail}',
    loadFailed: 'Failed to load data.',
    saveFailed: 'Failed to save changes.'
  }
}
