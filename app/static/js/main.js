/**
 * 饮食健康管理系统主JavaScript文件
 * 包含全站通用的JavaScript功能
 */

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    console.log('饮食健康管理系统已加载');
    
    // 初始化闪现消息自动消失功能
    initFlashMessages();
    
    // 初始化表单验证
    initFormValidation();
});

/**
 * 初始化闪现消息自动消失功能
 */
function initFlashMessages() {
    const flashMessages = document.querySelectorAll('.flash-messages .alert');
    flashMessages.forEach(function(message) {
        // 5秒后自动关闭消息
        setTimeout(function() {
            const alert = bootstrap.Alert.getOrCreateInstance(message);
            alert.close();
        }, 5000);
    });
}

/**
 * 初始化表单验证
 */
function initFormValidation() {
    // 获取所有需要验证的表单
    const forms = document.querySelectorAll('.needs-validation');
    
    // 为每个表单添加提交事件监听
    Array.from(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
}

/**
 * 格式化日期
 * @param {Date} date - 要格式化的日期对象
 * @param {string} format - 格式字符串，例如 'YYYY-MM-DD'
 * @returns {string} 格式化后的日期字符串
 */
function formatDate(date, format = 'YYYY-MM-DD') {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    
    let result = format;
    result = result.replace('YYYY', year);
    result = result.replace('MM', month);
    result = result.replace('DD', day);
    
    return result;
}

/**
 * 创建营养图表
 * @param {string} canvasId - Canvas元素ID
 * @param {object} data - 图表数据
 * @param {object} options - 图表选项
 */
function createNutritionChart(canvasId, data, options = {}) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;
    
    // 默认选项
    const defaultOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                position: 'top',
            },
            tooltip: {
                callbacks: {
                    label: function(context) {
                        return context.dataset.label + ': ' + context.raw + 'g';
                    }
                }
            }
        }
    };
    
    // 合并选项
    const chartOptions = {...defaultOptions, ...options};
    
    // 创建图表
    new Chart(ctx, {
        type: 'doughnut',
        data: data,
        options: chartOptions
    });
} 