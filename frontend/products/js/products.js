// ======================================
// 1. BACKEND API CONFIGURATION
// ======================================

const API_BASE_URL = window.STOCKFLOW_CONFIG.API_BASE_URL;

const PRODUCT_API = `${API_BASE_URL}/products`;

const CATEGORY_API = `${API_BASE_URL}/categories`;

const SUPPLIER_API = `${API_BASE_URL}/suppliers`;

const PROFILE_API = `${API_BASE_URL}/auth/me`;

const LOGIN_PAGE = "../authentication/login.html";

const TOKEN_KEY = "access_token";


// ======================================
// 2. GET HTML ELEMENTS
// ======================================

const loadingSection =
    document.getElementById("loadingSection");

const appContent =
    document.getElementById("appContent");

const currentUserName =
    document.getElementById("currentUserName");

const formSection =
    document.getElementById("formSection");

const productForm =
    document.getElementById("productForm");

const formTitle =
    document.getElementById("formTitle");

const skuInput =
    document.getElementById("sku");

const productNameInput =
    document.getElementById("productName");

const barcodeInput =
    document.getElementById("barcode");

const categoryInput =
    document.getElementById("category");

const supplierInput =
    document.getElementById("supplier");

const descriptionInput =
    document.getElementById("description");

const purchasePriceInput =
    document.getElementById("purchasePrice");

const sellingPriceInput =
    document.getElementById("sellingPrice");

const unitInput =
    document.getElementById("unit");

const reorderLevelInput =
    document.getElementById("reorderLevel");

const profitPreview =
    document.getElementById("profitPreview");

const submitButton =
    document.getElementById("submitButton");

const cancelButton =
    document.getElementById("cancelButton");

const message =
    document.getElementById("message");

const productsTableBody =
    document.getElementById("productsTableBody");

const purchasePriceHeader =
    document.getElementById("purchasePriceHeader");

const searchInput =
    document.getElementById("searchInput");

const categoryFilter =
    document.getElementById("categoryFilter");

const supplierFilter =
    document.getElementById("supplierFilter");

const statusFilter =
    document.getElementById("statusFilter");

const searchButton =
    document.getElementById("searchButton");

const resetButton =
    document.getElementById("resetButton");

const totalProducts =
    document.getElementById("totalProducts");

const tableStatus =
    document.getElementById("tableStatus");

const previousButton =
    document.getElementById("previousButton");

const nextButton =
    document.getElementById("nextButton");

const pageInfo =
    document.getElementById("pageInfo");

const logoutButton =
    document.getElementById("logoutButton");

const productDialog =
    document.getElementById("productDialog");

const productDetails =
    document.getElementById("productDetails");

const closeDialogButton =
    document.getElementById("closeDialogButton");


// ======================================
// 3. MODULE STATE MANAGEMENT
// ======================================

let currentUser = null;

let editingProductId = null;

let currentPage = 1;

let totalRecords = 0;

let categories = [];

let suppliers = [];

let supplierLoadFailed = false;

let editingOriginalSupplierId = null;

let isSubmitting = false;

let isLoadingProducts = false;

let isEditingLoading = false;

let isStatusUpdating = false;

let isViewingProduct = false;

let masterDataLoaded = false;

const PAGE_SIZE = 20;

const WRITE_ALLOWED_ROLES = [

    "ADMIN",

    "MANAGER"

];

const READ_ALLOWED_ROLES = [

    "ADMIN",

    "MANAGER",

    "SALES_STAFF",

    "WAREHOUSE_STAFF"

];


// ======================================
// 4. AUTHENTICATION MANAGEMENT
// ======================================

function getAccessToken() {

    return sessionStorage.getItem(TOKEN_KEY);

}


function redirectToLogin() {

    sessionStorage.removeItem(TOKEN_KEY);

    window.location.replace(LOGIN_PAGE);

}


function handleLogout() {

    redirectToLogin();

}


function canManageProducts() {

    return currentUser !== null &&

        WRITE_ALLOWED_ROLES.includes(
            currentUser.role
        );

}


// ======================================
// 5. MESSAGE MANAGEMENT
// ======================================

function showMessage(text, type) {

    message.textContent = text;

    message.className = `message ${type}`;

    message.hidden = false;

}


function clearMessage() {

    message.textContent = "";

    message.hidden = true;

}


// ======================================
// 6. API ERROR HANDLING
// ======================================

async function getErrorMessage(response) {

    try {

        const data = await response.json();

        if (typeof data.detail === "string") {

            return data.detail;

        }

    } catch (error) {

        // Use fallback message

    }

    if (response.status === 422) {

        return "Please enter valid product information.";

    }

    if (response.status === 403) {

        return "You do not have permission.";

    }

    return `Request failed (${response.status}).`;

}


// ======================================
// 7. AUTHENTICATED API REQUEST
// ======================================

async function apiRequest(url, options = {}) {

    const token = getAccessToken();

    if (!token) {

        redirectToLogin();

        throw new Error(
            "Authentication required."
        );

    }

    const headers = {

        ...options.headers,

        "Authorization": `Bearer ${token}`

    };

    if (options.body) {

        headers["Content-Type"] =
            "application/json";

    }

    const response = await fetch(url, {

        ...options,

        headers: headers,

        cache: "no-store",

        signal: AbortSignal.timeout(15000)

    });

    // Handle expired authentication
    if (
        response.status === 401 ||
        (
            url === PROFILE_API &&
            response.status === 403
        )
    ) {

        redirectToLogin();

        throw new Error(
            "Session expired or unavailable."
        );

    }

    if (!response.ok) {

        throw new Error(
            await getErrorMessage(response)
        );

    }

    if (response.status === 204) {

        return null;

    }

    return await response.json();

}


// ======================================
// 8. VERIFY USER SESSION
// ======================================

async function verifySession() {

    if (!getAccessToken()) {

        redirectToLogin();

        return false;

    }

    currentUser = await apiRequest(
        PROFILE_API
    );

    if (!currentUser.is_active) {

        redirectToLogin();

        return false;

    }

    if (
        !READ_ALLOWED_ROLES.includes(
            currentUser.role
        )
    ) {

        loadingSection.textContent =
            "Access denied.";

        return false;

    }

    currentUserName.textContent =
        `${currentUser.name} (${currentUser.role})`;

    formSection.hidden =
        !canManageProducts();

    purchasePriceHeader.hidden =
        !canManageProducts();

    return true;

}


// ======================================
// 9. FORMAT CURRENCY
// ======================================

function formatCurrency(value) {

    if (value === null || value === undefined) {

        return "-";

    }

    const parts = String(value).split(".");

    if (!/^-?\d+$/.test(parts[0])) {

        return "-";

    }

    const integerPart = BigInt(parts[0]);

    const formatted = integerPart.toLocaleString(
        "en-IN"
    );

    const decimalPart = (parts[1] || "")
        .padEnd(2, "0")
        .slice(0, 2);

    return `₹${formatted}.${decimalPart}`;

}


// ======================================
// 10. CONVERT MONEY INTO PAISE
// ======================================

function moneyToPaise(value) {

    const normalized = String(value).trim();

    if (
        !/^\d{1,16}(\.\d{1,2})?$/.test(normalized)
    ) {

        throw new Error(
            "Enter a valid price with up to two decimal places."
        );

    }

    const parts = normalized.split(".");

    const rupees = BigInt(parts[0]);

    const paise = BigInt(
        (parts[1] || "").padEnd(2, "0")
    );

    return rupees * 100n + paise;

}


// ======================================
// 11. CALCULATE PROFIT PREVIEW
// ======================================

function calculateProfitPreview() {

    try {

        const purchase = moneyToPaise(
            purchasePriceInput.value || "0"
        );

        const selling = moneyToPaise(
            sellingPriceInput.value || "0"
        );

        const profit = selling - purchase;

        const absoluteProfit =
            profit < 0n ? -profit : profit;

        const rupees = absoluteProfit / 100n;

        const paise = String(
            absoluteProfit % 100n
        ).padStart(2, "0");

        const sign = profit < 0n ? "-" : "";

        profitPreview.textContent =
            `${sign}₹${rupees.toLocaleString("en-IN")}.${paise}`;

        profitPreview.classList.toggle(
            "negative",
            profit < 0n
        );

    } catch (error) {

        profitPreview.textContent = "—";

        profitPreview.classList.remove(
            "negative"
        );

    }

}


// ======================================
// 12. LOAD PAGINATED MASTER DATA
// ======================================

async function loadAllMasterRecords(apiUrl) {

    const records = [];

    let page = 1;

    const pageSize = 100;

    while (true) {

        const parameters = new URLSearchParams({

            page: String(page),

            page_size: String(pageSize)

        });

        const data = await apiRequest(
            `${apiUrl}?${parameters.toString()}`
        );

        if (Array.isArray(data)) {

            return data;

        }

        if (
            !Array.isArray(data.items) ||
            !Number.isInteger(data.total)
        ) {

            throw new Error(
                "Invalid master data response."
            );

        }

        records.push(...data.items);

        if (
            records.length >= data.total ||
            data.items.length === 0
        ) {

            break;

        }

        page++;

    }

    return records;

}


// ======================================
// 13. CREATE DROPDOWN OPTION
// ======================================

function createOption(value, label) {

    const option =
        document.createElement("option");

    option.value = String(value);

    option.textContent = label;

    return option;

}


// ======================================
// 14. LOAD DYNAMIC CATEGORIES
// ======================================

async function loadCategories() {

    // GET categories from backend
    categories = await loadAllMasterRecords(
        CATEGORY_API
    );

    categoryInput.replaceChildren(

        createOption("", "Select Category")

    );

    categoryFilter.replaceChildren(

        createOption("", "All Categories")

    );

    categories.forEach(function (category) {

        const categoryName =
            category.name ??
            category.category_name;

        if (!categoryName) {

            throw new Error(
                "Category name field is missing."
            );

        }

        // Show only active categories in form
        if (category.is_active) {

            categoryInput.appendChild(

                createOption(
                    category.id,
                    categoryName
                )

            );

        }

        // Show all categories in filters
        categoryFilter.appendChild(

            createOption(
                category.id,
                categoryName
            )

        );

    });

}


// ======================================
// 15. LOAD DYNAMIC SUPPLIERS
// ======================================

async function loadSuppliers() {

    // GET suppliers from backend
    const loadedSuppliers = await loadAllMasterRecords(
        SUPPLIER_API
    );

    // Supplier API records use company_name; reject malformed records.
    loadedSuppliers.forEach(function (supplier, index) {

        if (
            !supplier ||
            !Number.isSafeInteger(supplier.id) ||
            supplier.id <= 0 ||
            typeof supplier.company_name !== "string" ||
            !supplier.company_name.trim() ||
            typeof supplier.is_active !== "boolean"
        ) {

            throw new Error(
                `Supplier record ${index + 1} is invalid.`
            );

        }

    });

    suppliers = loadedSuppliers;

    supplierLoadFailed = false;

    supplierInput.replaceChildren(

        createOption("", "No Supplier Selected")

    );

    supplierFilter.replaceChildren(

        createOption("", "All Suppliers")

    );

    suppliers.forEach(function (supplier) {

        const supplierName =
            supplier.company_name.trim();

        // Show only active suppliers in form
        if (supplier.is_active) {

            supplierInput.appendChild(

                createOption(
                    supplier.id,
                    supplierName
                )

            );

        }

        // Show all suppliers in filters
        supplierFilter.appendChild(

            createOption(
                supplier.id,
                supplierName
            )

        );

    });

}


// ======================================
// 16. LOAD ALL PRODUCTS
// ======================================

async function loadProducts() {

    if (isLoadingProducts) {

        return;

    }

    isLoadingProducts = true;

    searchButton.disabled = true;

    resetButton.disabled = true;

    categoryFilter.disabled = true;

    supplierFilter.disabled = true;

    statusFilter.disabled = true;

    updatePagination();

    tableStatus.textContent =
        "Loading products...";

    try {

        let data;

        do {

            const parameters =
                new URLSearchParams();

            parameters.set(
                "page",
                currentPage
            );

            parameters.set(
                "page_size",
                PAGE_SIZE
            );

            // Search filter
            if (searchInput.value.trim()) {

                parameters.set(
                    "search",
                    searchInput.value.trim()
                );

            }

            // Category filter
            if (categoryFilter.value) {

                parameters.set(
                    "category_id",
                    categoryFilter.value
                );

            }

            // Supplier filter
            if (supplierFilter.value) {

                parameters.set(
                    "supplier_id",
                    supplierFilter.value
                );

            }

            // Status filter
            if (statusFilter.value !== "") {

                parameters.set(
                    "is_active",
                    statusFilter.value
                );

            }

            // GET product records
            data = await apiRequest(
                `${PRODUCT_API}?${parameters.toString()}`
            );

            totalRecords = data.total;

            const totalPages = Math.max(
                1,
                Math.ceil(totalRecords / PAGE_SIZE)
            );

            if (currentPage <= totalPages) {

                break;

            }

            currentPage = totalPages;

        } while (true);

        renderProducts(data.items);

        totalProducts.textContent =
            `Total: ${totalRecords}`;

        tableStatus.textContent =
            data.items.length === 0
                ? "No products found."
                : "";

    } catch (error) {

        productsTableBody.replaceChildren();

        totalRecords = 0;

        currentPage = 1;

        totalProducts.textContent = "Total: —";

        tableStatus.textContent =
            "Unable to load products.";

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isLoadingProducts = false;

        searchButton.disabled = false;

        resetButton.disabled = false;

        categoryFilter.disabled = false;

        supplierFilter.disabled = false;

        statusFilter.disabled = false;

        updatePagination();

    }

}


// ======================================
// 17. CREATE TABLE CELL
// ======================================

function createCell(value) {

    const cell =
        document.createElement("td");

    cell.textContent =
        String(value ?? "-");

    return cell;

}


// ======================================
// 18. CREATE ACTION BUTTON
// ======================================

function createActionButton(
    label,
    className,
    callback
) {

    const button =
        document.createElement("button");

    button.type = "button";

    button.textContent = label;

    button.className =
        `button ${className}`;

    button.addEventListener(
        "click",
        callback
    );

    return button;

}


// ======================================
// 19. RENDER PRODUCT RECORDS
// ======================================

function renderProducts(products) {

    productsTableBody.replaceChildren();

    products.forEach(function (product) {

        const row =
            document.createElement("tr");

        // Product ID
        row.appendChild(
            createCell(product.id)
        );

        // SKU
        row.appendChild(
            createCell(product.sku)
        );

        // Product name
        row.appendChild(
            createCell(product.product_name)
        );

        // Category name
        row.appendChild(
            createCell(product.category_name)
        );

        // Supplier name
        row.appendChild(
            createCell(product.supplier_name)
        );

        // Purchase price for authorized roles
        if (canManageProducts()) {

            row.appendChild(

                createCell(
                    formatCurrency(
                        product.purchase_price
                    )
                )

            );

        }

        // Selling price
        row.appendChild(

            createCell(
                formatCurrency(
                    product.selling_price
                )
            )

        );

        // Product unit
        row.appendChild(
            createCell(product.unit)
        );

        // Reorder level
        row.appendChild(
            createCell(product.reorder_level)
        );

        // Product status
        const statusCell =
            document.createElement("td");

        const statusLabel =
            document.createElement("span");

        statusLabel.textContent =
            product.is_active
                ? "Active"
                : "Inactive";

        statusLabel.className =
            product.is_active
                ? "status active"
                : "status inactive";

        statusCell.appendChild(statusLabel);

        row.appendChild(statusCell);

        // Product actions
        const actionCell =
            document.createElement("td");

        const actionContainer =
            document.createElement("div");

        actionContainer.className =
            "table-actions";

        // View button
        const viewButton = createActionButton(

            "View",

            "button-secondary",

            function () {

                viewProduct(product.id);

            }

        );

        actionContainer.appendChild(viewButton);

        // Write permissions
        if (canManageProducts()) {

            const editButton = createActionButton(

                "Edit",

                "button-primary",

                function () {

                    startEditProduct(product.id);

                }

            );

            actionContainer.appendChild(
                editButton
            );

            const statusButton = createActionButton(

                product.is_active
                    ? "Deactivate"
                    : "Activate",

                product.is_active
                    ? "button-danger"
                    : "button-success",

                function () {

                    changeProductStatus(
                        product,
                        statusButton
                    );

                }

            );

            actionContainer.appendChild(
                statusButton
            );

        }

        actionCell.appendChild(
            actionContainer
        );

        row.appendChild(actionCell);

        productsTableBody.appendChild(row);

    });

}


// ======================================
// 20. VALIDATE PRODUCT FORM
// ======================================

function validateProductForm() {

    const sku = skuInput.value
        .trim()
        .toUpperCase();

    if (!/^[A-Z0-9_-]{2,50}$/.test(sku)) {

        throw new Error(
            "Enter a valid product SKU."
        );

    }

    if (productNameInput.value.trim().length < 2) {

        throw new Error(
            "Enter a valid product name."
        );

    }

    // Validate category
    const selectedCategory = categories.find(

        function (category) {

            return String(category.id) ===
                categoryInput.value;

        }

    );

    if (
        !selectedCategory ||
        !selectedCategory.is_active
    ) {

        throw new Error(
            "Select an active category."
        );

    }

    // Validate optional supplier
    if (supplierInput.value) {

        const selectedSupplier = suppliers.find(

            function (supplier) {

                return String(supplier.id) ===
                    supplierInput.value;

            }

        );

        const unchangedSupplierDuringLoadFailure =
            supplierLoadFailed &&
            editingProductId !== null &&
            editingOriginalSupplierId !== null &&
            supplierInput.value ===
                String(editingOriginalSupplierId);

        if (
            (
                !selectedSupplier ||
                !selectedSupplier.is_active
            ) &&
            !unchangedSupplierDuringLoadFailure
        ) {

            throw new Error(
                "Select an active supplier."
            );

        }

    }

    // Validate prices
    moneyToPaise(
        purchasePriceInput.value
    );

    moneyToPaise(
        sellingPriceInput.value
    );

    // Validate unit
    if (!unitInput.value) {

        throw new Error(
            "Please select a product unit."
        );

    }

    // Validate reorder level
    const reorderLevel = Number(
        reorderLevelInput.value
    );

    if (
        reorderLevelInput.value.trim() === "" ||
        !Number.isInteger(reorderLevel) ||
        reorderLevel < 0 ||
        reorderLevel > 2147483647
    ) {

        throw new Error(
            "Enter a valid reorder level."
        );

    }

}


// ======================================
// 21. BUILD PRODUCT REQUEST DATA
// ======================================

function getProductFormData() {

    return {

        sku: skuInput.value
            .trim()
            .toUpperCase(),

        product_name:
            productNameInput.value.trim(),

        barcode:
            barcodeInput.value.trim() || null,

        category_id:
            Number(categoryInput.value),

        supplier_id:
            supplierInput.value
                ? Number(supplierInput.value)
                : null,

        description:
            descriptionInput.value.trim() || null,

        purchase_price:
            purchasePriceInput.value,

        selling_price:
            sellingPriceInput.value,

        unit:
            unitInput.value,

        reorder_level:
            Number(reorderLevelInput.value)

    };

}


// ======================================
// 22. CREATE PRODUCT
// ======================================

async function createProduct() {

    const productData =
        getProductFormData();

    // POST request
    return await apiRequest(

        PRODUCT_API,

        {

            method: "POST",

            body: JSON.stringify(productData)

        }

    );

}


// ======================================
// 23. VIEW PRODUCT DETAILS
// ======================================

async function viewProduct(productId) {

    if (isViewingProduct) {

        return;

    }

    isViewingProduct = true;

    try {

        // GET individual product
        const product = await apiRequest(
            `${PRODUCT_API}/${productId}`
        );

        productDetails.replaceChildren();

        const fields = [

            ["Product ID", product.id],

            ["SKU", product.sku],

            ["Product Name", product.product_name],

            ["Barcode", product.barcode],

            ["Category", product.category_name],

            ["Supplier", product.supplier_name],

            [
                "Selling Price",
                formatCurrency(product.selling_price)
            ],

            ["Unit", product.unit],

            ["Reorder Level", product.reorder_level],

            ["Description", product.description],

            [
                "Status",
                product.is_active
                    ? "Active"
                    : "Inactive"
            ],

            [
                "Created At",
                new Date(
                    product.created_at
                ).toLocaleString("en-IN")
            ],

            [
                "Updated At",
                new Date(
                    product.updated_at
                ).toLocaleString("en-IN")
            ]

        ];

        if (canManageProducts()) {

            fields.push([

                "Purchase Price",

                formatCurrency(
                    product.purchase_price
                )

            ]);

        }

        fields.forEach(function ([label, value]) {

            const row =
                document.createElement("div");

            row.className = "detail-row";

            const labelElement =
                document.createElement("strong");

            labelElement.textContent =
                `${label}: `;

            const valueElement =
                document.createElement("span");

            valueElement.textContent =
                String(value ?? "-");

            row.appendChild(labelElement);

            row.appendChild(valueElement);

            productDetails.appendChild(row);

        });

        if (!productDialog.open) {

            productDialog.showModal();

        }

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isViewingProduct = false;

    }

}


// ======================================
// 24. LOAD PRODUCT FOR EDITING
// ======================================

async function startEditProduct(productId) {

    if (
        !canManageProducts() ||
        !masterDataLoaded ||
        isSubmitting ||
        isEditingLoading ||
        isStatusUpdating
    ) {

        return;

    }

    clearMessage();

    isEditingLoading = true;

    submitButton.disabled = true;

    cancelButton.disabled = true;

    try {

        // GET selected product
        const product = await apiRequest(
            `${PRODUCT_API}/${productId}`
        );

        editingProductId = product.id;

        clearTemporarySelectOptions();

        editingOriginalSupplierId =
            product.supplier_id ?? null;

        // Populate product form
        skuInput.value = product.sku;

        productNameInput.value =
            product.product_name;

        barcodeInput.value =
            product.barcode || "";

        categoryInput.value =
            String(product.category_id);

        supplierInput.value =
            product.supplier_id
                ? String(product.supplier_id)
                : "";

        // Show existing inactive category
        if (!categoryInput.value) {

            const option = createOption(

                product.category_id,

                `${product.category_name} (Inactive)`

            );

            option.disabled = true;

            categoryInput.appendChild(option);

            categoryInput.value =
                String(product.category_id);

        }

        // Show existing inactive supplier
        if (
            product.supplier_id &&
            !supplierInput.value
        ) {

            const option = createOption(

                product.supplier_id,

                supplierLoadFailed
                    ? `${product.supplier_name || "Existing supplier"} (list unavailable)`
                    : `${product.supplier_name} (Inactive)`

            );

            option.disabled = true;

            supplierInput.appendChild(option);

            supplierInput.value =
                String(product.supplier_id);

        }

        descriptionInput.value =
            product.description || "";

        purchasePriceInput.value =
            product.purchase_price;

        sellingPriceInput.value =
            product.selling_price;

        unitInput.value =
            product.unit;

        reorderLevelInput.value =
            product.reorder_level;

        // Update form mode
        formTitle.textContent =
            "Update Product";

        submitButton.textContent =
            "Update Product";

        cancelButton.hidden = false;

        calculateProfitPreview();

        productForm.scrollIntoView({

            behavior: "smooth"

        });

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isEditingLoading = false;

        submitButton.disabled =
            !masterDataLoaded;

        cancelButton.disabled = false;

    }

}


// ======================================
// 25. UPDATE PRODUCT
// ======================================

async function updateProduct() {

    const productData =
        getProductFormData();

    // PUT request
    return await apiRequest(

        `${PRODUCT_API}/${editingProductId}`,

        {

            method: "PUT",

            body: JSON.stringify(productData)

        }

    );

}


// ======================================
// 26. RESET PRODUCT FORM
// ======================================

function clearTemporarySelectOptions() {

    categoryInput
        .querySelectorAll("option:disabled")
        .forEach(function (option) {

            option.remove();

        });

    supplierInput
        .querySelectorAll("option:disabled")
        .forEach(function (option) {

            option.remove();

        });

}

function resetForm() {

    editingProductId = null;

    editingOriginalSupplierId = null;

    productForm.reset();

    clearTemporarySelectOptions();

    formTitle.textContent =
        "Create New Product";

    submitButton.textContent =
        "Create Product";

    cancelButton.hidden = true;

    calculateProfitPreview();

}


// ======================================
// 27. REFRESH PRODUCT LIST
// ======================================

async function refreshProducts() {

    while (isLoadingProducts) {

        await new Promise(function (resolve) {

            setTimeout(resolve, 50);

        });

    }

    await loadProducts();

}


// ======================================
// 28. HANDLE FORM SUBMISSION
// ======================================

async function handleFormSubmit(event) {

    event.preventDefault();

    if (
        !canManageProducts() ||
        !masterDataLoaded ||
        isSubmitting ||
        isEditingLoading ||
        isStatusUpdating
    ) {

        return;

    }

    clearMessage();

    isSubmitting = true;

    submitButton.disabled = true;

    cancelButton.disabled = true;

    try {

        // Validate input values
        validateProductForm();

        // Check create or update mode
        if (editingProductId !== null) {

            await updateProduct();

            showMessage(
                "Product updated successfully.",
                "success"
            );

        } else {

            await createProduct();

            currentPage = 1;

            searchInput.value = "";

            categoryFilter.value = "";

            supplierFilter.value = "";

            statusFilter.value = "";

            showMessage(
                "Product created successfully.",
                "success"
            );

        }

        // Reset form
        resetForm();

        // GET latest product records
        await refreshProducts();

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isSubmitting = false;

        submitButton.disabled =
            !masterDataLoaded;

        cancelButton.disabled = false;

    }

}


// ======================================
// 29. ACTIVATE OR DEACTIVATE PRODUCT
// ======================================

async function changeProductStatus(
    product,
    actionButton
) {

    if (
        !canManageProducts() ||
        isSubmitting ||
        isEditingLoading ||
        isStatusUpdating
    ) {

        return;

    }

    const action = product.is_active
        ? "deactivate"
        : "activate";

    const confirmed = window.confirm(
        `Are you sure you want to ${action} ${product.product_name}?`
    );

    if (!confirmed) {

        return;

    }

    clearMessage();

    isStatusUpdating = true;

    actionButton.disabled = true;

    try {

        // PATCH request
        await apiRequest(

            `${PRODUCT_API}/${product.id}/${action}`,

            {

                method: "PATCH"

            }

        );

        showMessage(
            `Product ${action}d successfully.`,
            "success"
        );

        await refreshProducts();

    } catch (error) {

        showMessage(
            error.message,
            "error"
        );

    } finally {

        isStatusUpdating = false;

        actionButton.disabled = false;

    }

}


// ======================================
// 30. UPDATE PAGINATION
// ======================================

function updatePagination() {

    const totalPages = Math.max(

        1,

        Math.ceil(totalRecords / PAGE_SIZE)

    );

    pageInfo.textContent =
        `Page ${currentPage} of ${totalPages}`;

    previousButton.disabled =
        isLoadingProducts ||
        currentPage <= 1;

    nextButton.disabled =
        isLoadingProducts ||
        currentPage >= totalPages;

}


// ======================================
// 31. SEARCH PRODUCTS
// ======================================

function searchProducts() {

    if (isLoadingProducts) {

        return;

    }

    currentPage = 1;

    loadProducts();

}


// ======================================
// 32. RESET FILTERS
// ======================================

function resetFilters() {

    if (isLoadingProducts) {

        return;

    }

    searchInput.value = "";

    categoryFilter.value = "";

    supplierFilter.value = "";

    statusFilter.value = "";

    currentPage = 1;

    loadProducts();

}


// ======================================
// 33. EVENT LISTENERS
// ======================================

productForm.addEventListener(
    "submit",
    handleFormSubmit
);

cancelButton.addEventListener(
    "click",
    resetForm
);

purchasePriceInput.addEventListener(
    "input",
    calculateProfitPreview
);

sellingPriceInput.addEventListener(
    "input",
    calculateProfitPreview
);

skuInput.addEventListener(
    "input",
    function () {

        skuInput.value =
            skuInput.value.toUpperCase();

    }
);

searchButton.addEventListener(
    "click",
    searchProducts
);

resetButton.addEventListener(
    "click",
    resetFilters
);

categoryFilter.addEventListener(
    "change",
    searchProducts
);

supplierFilter.addEventListener(
    "change",
    searchProducts
);

statusFilter.addEventListener(
    "change",
    searchProducts
);

searchInput.addEventListener(
    "keydown",
    function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            searchProducts();

        }

    }
);

previousButton.addEventListener(
    "click",
    function () {

        if (
            currentPage > 1 &&
            !isLoadingProducts
        ) {

            currentPage--;

            loadProducts();

        }

    }
);

nextButton.addEventListener(
    "click",
    function () {

        const totalPages = Math.ceil(
            totalRecords / PAGE_SIZE
        );

        if (
            currentPage < totalPages &&
            !isLoadingProducts
        ) {

            currentPage++;

            loadProducts();

        }

    }
);

closeDialogButton.addEventListener(
    "click",
    function () {

        productDialog.close();

    }
);

logoutButton.addEventListener(
    "click",
    handleLogout
);


// ======================================
// 34. INITIALIZE PRODUCT MODULE
// ======================================

async function initializeProducts() {

    try {

        // Verify authentication
        const authorized =
            await verifySession();

        if (!authorized) {

            return;

        }

        // Display application
        loadingSection.hidden = true;

        appContent.hidden = false;

        // Hide supplier filter immediately for non-management roles even if categories fail
        if (!canManageProducts()) {

            supplierFilter.closest(
                ".form-group"
            ).hidden = true;

        }

        // Load product records
        await loadProducts();

        // Load category dropdown
        try {

            await loadCategories();

        } catch (error) {

            categoryInput.replaceChildren(
                createOption("", "Categories unavailable")
            );

            categoryFilter.disabled = true;

            showMessage(
                `Category loading failed: ${error.message}`,
                "error"
            );

            return;

        }

        // Load supplier dropdown
        if (canManageProducts()) {

            try {

                await loadSuppliers();

            } catch (error) {

                // A supplier is optional in ProductCreate and ProductUpdate.
                supplierLoadFailed = true;

                suppliers = [];

                supplierInput.replaceChildren(
                    createOption("", "Suppliers unavailable")
                );

                supplierFilter.disabled = true;

                showMessage(
                    `Supplier data could not be loaded: ${error.message}. You can continue without selecting a supplier.`,
                    "error"
                );

            }

        }

        masterDataLoaded = true;

        // Enable form only for authorized roles
        submitButton.disabled =
            !canManageProducts() ||
            !categories.some(function (category) {

                return category.is_active;

            });

        calculateProfitPreview();

    } catch (error) {

        loadingSection.replaceChildren();
        const errSpan = document.createElement("span");
        errSpan.textContent = `Unable to initialize: ${error.message} `;
        const loginLink = document.createElement("a");
        loginLink.href = "../authentication/login.html";
        loginLink.textContent = "Back to Login";
        loadingSection.append(errSpan, loginLink);

    }

}


// ======================================
// 35. REVALIDATE RESTORED PAGE
// ======================================

window.addEventListener(
    "pageshow",
    function (event) {

        if (event.persisted) {

            window.location.reload();

        }

    }
);


// ======================================
// 36. START PRODUCT MODULE
// ======================================

initializeProducts();
