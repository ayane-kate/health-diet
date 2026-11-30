/**
 * 饮食记录功能JavaScript文件
 * 处理食物记录表单和图片上传预览
 */

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    console.log('食物记录页面已加载');
    
    // 初始化图片上传预览
    initImagePreview();
    
    // 初始化记录类型选择器
    initMealTypeSelector();
});

/**
 * 初始化图片上传预览功能
 */
function initImagePreview() {
    const imageInput = document.getElementById('food_image');
    const previewContainer = document.getElementById('image_preview_container');
    const previewImage = document.getElementById('image_preview');
    const uploadButton = document.getElementById('upload_button');
    const removeButton = document.getElementById('remove_image_button');
    
    if (!imageInput || !previewContainer || !previewImage) return;
    
    // 监听文件选择变化
    imageInput.addEventListener('change', function() {
        if (this.files && this.files[0]) {
            const reader = new FileReader();
            
            reader.onload = function(e) {
                previewImage.src = e.target.result;
                previewContainer.classList.remove('d-none');
                uploadButton.textContent = '更换图片';
                
                if (removeButton) {
                    removeButton.classList.remove('d-none');
                }
            }
            
            reader.readAsDataURL(this.files[0]);
        }
    });
    
    // 移除图片功能
    if (removeButton) {
        removeButton.addEventListener('click', function(e) {
            e.preventDefault();
            previewImage.src = '';
            previewContainer.classList.add('d-none');
            imageInput.value = '';
            uploadButton.textContent = '上传图片';
            removeButton.classList.add('d-none');
        });
    }
}

/**
 * 初始化记录类型选择器
 */
function initMealTypeSelector() {
    const mealTypeRadios = document.querySelectorAll('input[name="meal_type"]');
    const mealTypeLabels = document.querySelectorAll('.meal-type-label');
    
    if (!mealTypeRadios.length || !mealTypeLabels.length) return;
    
    // 设置选择效果
    mealTypeRadios.forEach(function(radio) {
        radio.addEventListener('change', function() {
            // 移除所有标签的活动状态
            mealTypeLabels.forEach(label => {
                label.classList.remove('active');
            });
            
            // 为当前选中项添加活动状态
            if (this.checked) {
                const label = document.querySelector(`label[for="${this.id}"]`);
                if (label) {
                    label.classList.add('active');
                }
            }
        });
    });
}

/**
 * 切换文字/图片记录模式
 * @param {string} mode - 'text'或'image'
 */
function switchRecordMode(mode) {
    const textModeContainer = document.getElementById('text_record_container');
    const imageModeContainer = document.getElementById('image_record_container');
    const textModeTab = document.getElementById('text_mode_tab');
    const imageModeTab = document.getElementById('image_mode_tab');
    
    if (!textModeContainer || !imageModeContainer || !textModeTab || !imageModeTab) return;
    
    if (mode === 'text') {
        textModeContainer.classList.remove('d-none');
        imageModeContainer.classList.add('d-none');
        textModeTab.classList.add('active');
        imageModeTab.classList.remove('active');
    } else if (mode === 'image') {
        textModeContainer.classList.add('d-none');
        imageModeContainer.classList.remove('d-none');
        textModeTab.classList.remove('active');
        imageModeTab.classList.add('active');
    }
}

/**
 * 验证食物记录表单
 * @returns {boolean} 表单是否有效
 */
function validateFoodForm() {
    const textModeContainer = document.getElementById('text_record_container');
    const imageInput = document.getElementById('food_image');
    const descriptionInput = document.getElementById('food_description');
    const errorMsg = document.getElementById('form_error_message');
    
    // 重置错误消息
    if (errorMsg) {
        errorMsg.textContent = '';
        errorMsg.classList.add('d-none');
    }
    
    // 检查是否选择了记录类型
    const mealTypeSelected = document.querySelector('input[name="meal_type"]:checked');
    if (!mealTypeSelected) {
        if (errorMsg) {
            errorMsg.textContent = '请选择一个用餐类型';
            errorMsg.classList.remove('d-none');
        }
        return false;
    }
    
    // 如果是文字模式，检查描述是否填写
    if (!textModeContainer.classList.contains('d-none')) {
        if (!descriptionInput || descriptionInput.value.trim() === '') {
            if (errorMsg) {
                errorMsg.textContent = '请输入食物描述';
                errorMsg.classList.remove('d-none');
            }
            return false;
        }
    } else {
        // 如果是图片模式，检查是否上传了图片
        if (!imageInput || !imageInput.files || imageInput.files.length === 0) {
            if (errorMsg) {
                errorMsg.textContent = '请上传食物图片';
                errorMsg.classList.remove('d-none');
            }
            return false;
        }
    }
    
    return true;
} 