const canvas = new fabric.Canvas('c');

// Initialize Canvas
function initCanvas() {
    // Load remote image as background
    fabric.Image.fromURL(CONFIG.bgImageUrl, function (img) {
        // Use image dimensions for canvas
        canvas.setWidth(img.width);
        canvas.setHeight(img.height);
        canvas.bgImage = img; // Store for zoom
        canvas.setBackgroundImage(img, canvas.renderAll.bind(canvas));
        loadInitialLayout();
    });
}
initCanvas();

// Upload Background
window.uploadBackground = function (input) {
    if (input.files && input.files[0]) {
        const formData = new FormData();
        formData.append('background_image', input.files[0]);

        // Show loading state if needed
        // alert('正在上传...');

        fetch(CONFIG.bgUploadUrl, {
            method: 'POST',
            body: formData,
            headers: {
                'X-CSRFToken': CONFIG.csrfToken
            }
        })
            .then(response => response.json())
            .then(data => {
                if (data.status === 'success') {
                    // Fix: Append timestamp to prevent browser caching
                    const newUrl = data.url + '?t=' + new Date().getTime();
                    CONFIG.bgImageUrl = newUrl;

                    // Reload fabric image
                    fabric.Image.fromURL(newUrl, function (img) {
                        canvas.setWidth(img.width);
                        canvas.setHeight(img.height);
                        canvas.bgImage = img;
                        canvas.setBackgroundImage(img, canvas.renderAll.bind(canvas));
                        setTimeout(() => canvas.requestRenderAll(), 100); // Slight delay to ensure load
                    }, { crossOrigin: 'anonymous' });
                    // alert('背景更新成功');
                } else {
                    alert('上传失败: ' + data.message);
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('上传出错');
            });
    }
};

window.setTextAlign = function (align) {
    const activeObj = canvas.getActiveObject();
    if (activeObj && (activeObj.type === 'i-text' || activeObj.type === 'textbox')) {
        activeObj.set('textAlign', align);
        // Force render immediately to show effect
        canvas.requestRenderAll();
    }
};

// Add Text Function
// Zoom Controls
window.setZoom = function (scale) {
    canvas.setZoom(scale);
    canvas.setWidth(canvas.bgImage.width * scale);
    canvas.setHeight(canvas.bgImage.height * scale);
    canvas.renderAll();
    // Update Slider if exists
    document.getElementById('zoomLevel').innerText = Math.round(scale * 100) + '%';
};

// Add/Insert Text Function
window.insertPlaceholder = function (text, label) {
    const activeObj = canvas.getActiveObject();

    // Check if a Textbox is active and in editing mode
    if (activeObj && (activeObj.type === 'textbox' || activeObj.type === 'i-text')) {
        if (activeObj.isEditing) {
            // Insert at cursor
            const cursorPos = activeObj.selectionStart;
            const currentText = activeObj.text;
            const newText = currentText.slice(0, cursorPos) + text + currentText.slice(cursorPos);
            activeObj.set('text', newText);
            activeObj.selectionStart = cursorPos + text.length;
            activeObj.selectionEnd = cursorPos + text.length;

            // Dirty hack to force update
            activeObj.exitEditing();
            activeObj.enterEditing();
            canvas.renderAll();
            return;
        } else {
            // Append to text if selected but not editing? 
            // Or just Create New? Let's just Append for convenience often requested
            const currentText = activeObj.text;
            activeObj.set('text', currentText + text);
            canvas.renderAll();
            return;
        }
    }

    // Create new Textbox if nothing selected
    const textObj = new fabric.Textbox(text, {
        left: 100,
        top: 100,
        fontFamily: 'SimHei',
        fontSize: 30,
        fill: '#000000',
        content_key: label === 'custom' ? null : label,
        hasControls: true,
        width: 300,
        splitByGrapheme: true
    });
    canvas.add(textObj);
    canvas.setActiveObject(textObj);
};

// Keep old addText for backward compat or alias
window.addText = window.insertPlaceholder;


// Add QR Placeholder
window.addQRCode = function () {
    const rect = new fabric.Rect({
        left: 300,
        top: 300,
        width: 100,
        height: 100,
        fill: '#ccc',
        stroke: 'black',
        strokeWidth: 2,
        content_key: 'qrcode'
    });
    canvas.add(rect);
    canvas.setActiveObject(rect);
}

window.deleteActiveObject = function () {
    const activeObj = canvas.getActiveObject();
    if (activeObj) {
        canvas.remove(activeObj);
    }
}

// Property Binding
const fontSizeEl = document.getElementById('fontSize');
const fontColorEl = document.getElementById('fontColor');
const fontFamilyEl = document.getElementById('fontFamily');
const propPanel = document.getElementById('properties');
const fontVal = document.getElementById('font-val');

canvas.on('selection:created', updateProps);
canvas.on('selection:updated', updateProps);
canvas.on('selection:cleared', () => propPanel.style.display = 'none');

function updateProps() {
    const activeObj = canvas.getActiveObject();
    if (activeObj) {
        propPanel.style.display = 'block';
        if (activeObj.type === 'i-text' || activeObj.type === 'textbox') {
            fontSizeEl.value = activeObj.fontSize;
            fontVal.innerText = activeObj.fontSize;
            fontColorEl.value = activeObj.fill;
            fontFamilyEl.value = activeObj.fontFamily || 'SimHei';
        }
    }
}

fontSizeEl.addEventListener('input', function () {
    const activeObj = canvas.getActiveObject();
    if (activeObj && (activeObj.type === 'i-text' || activeObj.type === 'textbox')) {
        activeObj.set('fontSize', parseInt(this.value, 10));
        fontVal.innerText = this.value;
        canvas.requestRenderAll();
    }
});

fontColorEl.addEventListener('input', function () {
    const activeObj = canvas.getActiveObject();
    if (activeObj && (activeObj.type === 'i-text' || activeObj.type === 'textbox')) {
        activeObj.set('fill', this.value);
        canvas.requestRenderAll();
    }
});

fontFamilyEl.addEventListener('change', function () {
    const activeObj = canvas.getActiveObject();
    if (activeObj && (activeObj.type === 'i-text' || activeObj.type === 'textbox')) {
        activeObj.set('fontFamily', this.value);
        canvas.requestRenderAll();
    }
});

// Save Function
window.saveLayout = function () {
    const objects = canvas.getObjects();
    const layout = objects.map(obj => {
        return {
            content_key: obj.content_key,
            text: obj.text, // Save text content for Mail Merge
            x: obj.left,
            y: obj.top,
            width: obj.getScaledWidth(),
            height: obj.getScaledHeight(),
            fontSize: obj.fontSize || 0,
            fontFamily: obj.fontFamily || 'SimHei',
            color: obj.fill || '#000000',
            textAlign: obj.textAlign || 'left',
            type: obj.type
        };
    });

    fetch(CONFIG.saveUrl, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': CONFIG.csrfToken
        },
        body: JSON.stringify({ layout: layout })
    })
        .then(res => res.json())
        .then(data => {
            if (data.status === 'success') {
                alert('保存成功!');
            } else {
                alert('保存失败: ' + data.message);
            }
        })
        .catch(err => alert('网络错误'));
};

function loadInitialLayout() {
    if (!CONFIG.initialLayout || CONFIG.initialLayout.length === 0) return;

    CONFIG.initialLayout.forEach(item => {
        if (item.type === 'i-text' || item.type === 'textbox') {
            // Prefer saved text pattern, fallback to key if missing
            const textContent = item.text || item.content_key;
            const textObj = new fabric.Textbox(textContent, {
                left: item.x,
                top: item.y,
                fontSize: item.fontSize,
                fill: item.color,
                fontFamily: item.fontFamily || 'SimHei',
                content_key: item.content_key,
                textAlign: item.textAlign || 'left',
                width: item.width || 300,
                splitByGrapheme: true
            });
            canvas.add(textObj);
        } else if (item.content_key === 'qrcode') {
            const rect = new fabric.Rect({
                left: item.x,
                top: item.y,
                width: item.width,
                height: item.height,
                fill: '#ccc',
                stroke: 'black',
                strokeWidth: 2,
                content_key: 'qrcode'
            });
            canvas.add(rect);
        }
    });
}
