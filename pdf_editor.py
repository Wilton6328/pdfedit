#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF編輯器 - 使用PyQt6和PyMuPDF
功能包含：頁面管理、合併、文字標記、可拖曳文字框、縮放等
"""

import sys
import fitz  # PyMuPDF
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QFileDialog, QMessageBox, QToolBar, QGraphicsView,
    QGraphicsScene, QGraphicsRectItem, QGraphicsTextItem, QGraphicsPixmapItem,
    QListWidgetItem, QInputDialog
)
from PyQt6.QtCore import Qt, QRectF, pyqtSignal, QPointF
from PyQt6.QtGui import (
    QAction, QPixmap, QImage, QPen, QBrush, QColor, QFont, QTransform
)


class DraggableTextBox(QGraphicsTextItem):
    """可拖曳且可編輯的文字框，具有黃色背景和黑色邊框"""
    
    def __init__(self, text="文字框", parent=None):
        super().__init__(text, parent)
        # 預設可移動、可選取、可編輯
        self.setFlags(
            QGraphicsTextItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsTextItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsTextItem.GraphicsItemFlag.ItemIsFocusable
        )
        # 字型設定
        self.font_size = 12
        font = QFont("Arial", self.font_size)
        self.setFont(font)
        self.setDefaultTextColor(QColor(0, 0, 0))
        
        # 黃色背景框（更淡的顏色）
        self.background_rect = QGraphicsRectItem(self.boundingRect(), self)
        self.background_rect.setBrush(QBrush(QColor(255, 255, 0, 80)))  # 透明度從 150 降到 80
        self.background_rect.setPen(QPen(QColor(0, 0, 0), 2))
        self.background_rect.setZValue(-1)
        
    def mouseDoubleClickEvent(self, event):
        """雙擊進入編輯模式"""
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        super().mouseDoubleClickEvent(event)
        
    def focusOutEvent(self, event):
        """失去焦點時更新背景框大小"""
        super().focusOutEvent(event)
        self.background_rect.setRect(self.boundingRect())


class PDFCanvas(QGraphicsView):
    """PDF顯示畫布，使用QGraphicsView和Scene"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        
        self.current_page_image = None
        self.zoom_factor = 1.0
        self.zoom_factor = 1.0
        self.pending_highlight = False  # 等待框選區域來標記螢光筆
        self.pending_textbox = False    # 等待點擊位置來新增文字框
        
        # 用於框選的臨時矩形
        self.selection_rect = None
        self.selection_start = None
        
        # 維護自己的編輯物件列表（文字框和螢光筆）
        self.editable_items = []
        
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setRenderHint(self.renderHints())
        
    def display_page(self, page_image):
        """顯示PDF頁面圖片"""
        self.scene.clear()
        self.editable_items.clear()  # 清空編輯物件列表，防止操作已刪除的物件導致崩潰
        self.current_page_image = page_image
        
        # 將fitz.Pixmap轉換為QImage
        qimage = QImage(
            page_image.samples,
            page_image.width,
            page_image.height,
            page_image.stride,
            QImage.Format.Format_RGB888
        )
        
        pixmap = QPixmap.fromImage(qimage)
        pixmap_item = QGraphicsPixmapItem(pixmap)
        self.scene.addItem(pixmap_item)
        self.scene.setSceneRect(pixmap_item.boundingRect())
        
    def mousePressEvent(self, event):
        """處理滑鼠按下事件"""
        if event.button() == Qt.MouseButton.LeftButton:
            pos = self.mapToScene(event.pos())
            
            if self.pending_textbox:
                # 單次新增文字框
                textbox = DraggableTextBox("")
                textbox.setPos(pos)
                self.scene.addItem(textbox)
                self.editable_items.append(textbox)  # 加入編輯物件列表
                self.pending_textbox = False  # 新增後自動取消模式
                
            elif self.pending_highlight:
                # 開始框選區域
                self.selection_start = pos
                self.selection_rect = QGraphicsRectItem()
                self.selection_rect.setPen(QPen(QColor(255, 255, 0), 2, Qt.PenStyle.DashLine))
                self.selection_rect.setBrush(QBrush(QColor(255, 255, 0, 50)))
                self.scene.addItem(self.selection_rect)
        
        super().mousePressEvent(event)
        
    def mouseMoveEvent(self, event):
        """處理滑鼠移動事件（用於框選）"""
        if self.pending_highlight and self.selection_start and self.selection_rect:
            pos = self.mapToScene(event.pos())
            rect = QRectF(self.selection_start, pos).normalized()
            self.selection_rect.setRect(rect)
        
        super().mouseMoveEvent(event)
        
    def mouseReleaseEvent(self, event):
        """處理滑鼠釋放事件（完成框選）"""
        if event.button() == Qt.MouseButton.LeftButton and self.pending_highlight and self.selection_rect:
            # 將臨時框選矩形轉為永久螢光筆標記
            rect = self.selection_rect.rect()
            self.scene.removeItem(self.selection_rect)
            
            # 建立螢光筆標記（可選取和移動，更強的顏色）
            highlight = QGraphicsRectItem(rect)
            highlight.setBrush(QBrush(QColor(255, 255, 0, 75)))  # 透明度 150
            highlight.setPen(QPen(Qt.PenStyle.NoPen))
            highlight.setFlags(
                QGraphicsRectItem.GraphicsItemFlag.ItemIsMovable |
                QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable
            )
            highlight.setData(0, "highlight")  # 標記類型
            highlight.setZValue(0.25)  # 設在 PDF 內容上方，但因為半透明所以不會遮住文字
            self.scene.addItem(highlight)
            self.editable_items.append(highlight)  # 加入編輯物件列表
            
            # 重置狀態
            self.selection_rect = None
            self.selection_start = None
            self.pending_highlight = False
        
        super().mouseReleaseEvent(event)
        
    def keyPressEvent(self, event):
        """處理鍵盤事件（刪除選中物件、縮放）"""
        if event.key() == Qt.Key.Key_Delete:
            # 刪除所有選中的物件
            for item in self.scene.selectedItems():
                if item in self.editable_items:
                    self.scene.removeItem(item)
                    self.editable_items.remove(item)
        elif event.key() == Qt.Key.Key_Plus or event.key() == Qt.Key.Key_Equal:
            # + 鍵放大
            self.zoom_in()
        elif event.key() == Qt.Key.Key_Minus:
            # - 鍵縮小
            self.zoom_out()
        else:
            super().keyPressEvent(event)
        
    def zoom_in(self):
        """放大"""
        self.zoom_factor *= 1.2
        self.setTransform(QTransform().scale(self.zoom_factor, self.zoom_factor))
        
    def zoom_out(self):
        """縮小"""
        self.zoom_factor /= 1.2
        self.setTransform(QTransform().scale(self.zoom_factor, self.zoom_factor))
    
    def zoom_out(self):
        """縮小"""
        self.zoom_factor /= 1.2
        self.setTransform(QTransform().scale(self.zoom_factor, self.zoom_factor))
        
    def save_current_edits(self, page):
        """將當前場景的編輯內容寫入 PDF 頁面"""
        if not page:
            return
            
        # 遍歷所有編輯物件
        # 使用列表副本，避免在迭代過程中因為清空列表而出錯（雖然最後才清空）
        items = list(self.editable_items)
        
        for item in items:
            # 計算在 PDF 頁面上的位置 (場景座標 / 2 = PDF 座標)
            # 因為我們使用 Matrix(2, 2) 渲染，所以比例是 2x
            pos = item.pos()
            
            if isinstance(item, DraggableTextBox):
                text = item.toPlainText()
                fontsize = item.font_size
                
                # 計算 PDF 中的位置（場景座標 / 2）
                pdf_x = pos.x() / 2
                pdf_y = pos.y() / 2
                
                # 使用 PyMuPDF 計算文字的實際寬度
                # 檢測是否包含中文字符，選擇合適的字體
                has_cjk = any('\u4e00' <= c <= '\u9fff' for c in text)
                fontname = "china-ts" if has_cjk else "helv"
                
                text_width = fitz.get_text_length(text, fontname=fontname, fontsize=fontsize)
                text_height = fontsize * 1.2  # 行高約為字體大小的 1.2 倍
                
                # 計算背景框（根據實際文字大小，加上邊距）
                padding = 4
                pdf_rect = fitz.Rect(
                    pdf_x,
                    pdf_y,
                    pdf_x + text_width + padding * 2,
                    pdf_y + text_height + padding * 2
                )
                
                # 繪製背景 (黃色, alpha=0.3)
                page.draw_rect(pdf_rect, color=(0, 0, 0), fill=(1, 1, 0), fill_opacity=0.3, width=1)
                
                # 寫入文字（位於背景框內，加上邊距）
                text_pos = fitz.Point(
                    pdf_x + padding,
                    pdf_y + fontsize + padding  # baseline 位置
                )
                page.insert_text(
                    text_pos, 
                    text, 
                    fontsize=fontsize,  # 12pt
                    fontname=fontname,  # 根據文字內容自動選擇字體
                    color=(0, 0, 0)
                )
                
            elif isinstance(item, QGraphicsRectItem) and item.data(0) == "highlight":
                # 寫入螢光筆
                rect = item.rect()
                item_pos = item.pos() # 螢光筆可能有位移
                
                pdf_rect = fitz.Rect(
                    (item_pos.x() + rect.x()) / 2,
                    (item_pos.y() + rect.y()) / 2,
                    (item_pos.x() + rect.x() + rect.width()) / 2,
                    (item_pos.y() + rect.y() + rect.height()) / 2
                )
                
                # 繪製螢光筆 (黃色, alpha=75/255 ≈ 0.3)
                page.draw_rect(pdf_rect, color=None, fill=(1, 1, 0), fill_opacity=0.3)
        
        # 儲存後清空列表，因為它們變成了 PDF 原生內容
        self.editable_items.clear()


class MainWindow(QMainWindow):
    """PDF編輯器主視窗"""
    
    def __init__(self):
        super().__init__()
        self.pdf_document = None
        self.current_page_index = 0
        self.file_path = None
        self.is_dirty = False  # 檔案修改狀態
        
        self.init_ui()
        
    def init_ui(self):
        """初始化使用者介面"""
        self.setWindowTitle("PDF 編輯器")
        self.setGeometry(100, 100, 1200, 800)
        
        # 主佈局
        central_widget = QWidget()
        main_layout = QHBoxLayout()
        
        # 左側：頁面縮圖列表
        self.page_list = QListWidget()
        self.page_list.setMaximumWidth(200)
        self.page_list.itemClicked.connect(self.on_page_selected)
        main_layout.addWidget(self.page_list)
        
        # 右側：PDF畫布
        self.canvas = PDFCanvas()
        main_layout.addWidget(self.canvas)
        
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        
        # 建立選單列和工具列（必須在 canvas 建立之後）
        self.create_menus()
        self.create_toolbar()
        
    def create_menus(self):
        """建立選單列"""
        menubar = self.menuBar()
        
        # 檔案選單
        file_menu = menubar.addMenu("檔案(&F)")
        
        open_action = QAction("開啟(&O)", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)
        
        save_action = QAction("儲存(&S)", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)
        
        save_as_action = QAction("另存新檔(&A)", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self.save_as_file)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        merge_action = QAction("合併PDF(&M)", self)
        merge_action.triggered.connect(self.merge_pdf)
        file_menu.addAction(merge_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("離開(&X)", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 編輯選單
        edit_menu = menubar.addMenu("編輯(&E)")
        
        delete_page_action = QAction("刪除頁面(&D)", self)
        delete_page_action.triggered.connect(self.delete_page)
        edit_menu.addAction(delete_page_action)
        
        # 檢視選單
        view_menu = menubar.addMenu("檢視(&V)")
        
        zoom_in_action = QAction("放大(&I)", self)
        zoom_in_action.setShortcut("+")
        zoom_in_action.triggered.connect(self.canvas.zoom_in)
        view_menu.addAction(zoom_in_action)
        
        zoom_out_action = QAction("縮小(&O)", self)
        zoom_out_action.setShortcut("-")
        zoom_out_action.triggered.connect(self.canvas.zoom_out)
        view_menu.addAction(zoom_out_action)
        
    def create_toolbar(self):
        """建立工具列"""
        toolbar = QToolBar()
        self.addToolBar(toolbar)
        
        # 螢光筆工具（單次觸發）
        highlight_action = QAction("螢光筆標記", self)
        highlight_action.triggered.connect(self.activate_highlight)
        toolbar.addAction(highlight_action)
        
        toolbar.addSeparator()
        
        # 文字框工具（單次觸發）
        textbox_action = QAction("新增文字框", self)
        textbox_action.triggered.connect(self.activate_textbox)
        toolbar.addAction(textbox_action)
        
        toolbar.addSeparator()
        
        # 複製按鈕
        copy_action = QAction("複製選中物件", self)
        copy_action.setShortcut("Ctrl+C")
        copy_action.triggered.connect(self.duplicate_selected_item)
        toolbar.addAction(copy_action)
    
    def duplicate_selected_item(self):
        """複製當前選中的物件"""
        items = self.canvas.scene.selectedItems()
        if not items:
            self.statusBar().showMessage("未選中任何物件", 2000)
            return
            
        count = 0
        for item in items:
            if isinstance(item, DraggableTextBox):
                new_item = DraggableTextBox(item.toPlainText())
                new_item.setPos(item.pos().x() + 20, item.pos().y() + 20)
                self.canvas.scene.addItem(new_item)
                self.canvas.editable_items.append(new_item)
                count += 1
            elif isinstance(item, QGraphicsRectItem) and item.data(0) == "highlight":
                new_item = QGraphicsRectItem(item.rect())
                new_item.setBrush(item.brush())
                new_item.setPen(item.pen())
                new_item.setFlags(item.flags())
                new_item.setData(0, "highlight")
                new_item.setZValue(item.zValue())
                new_item.setPos(item.pos().x() + 20, item.pos().y() + 20)
                self.canvas.scene.addItem(new_item)
                self.canvas.editable_items.append(new_item)
                count += 1
        
        if count > 0:
            self.statusBar().showMessage(f"已複製 {count} 個物件", 2000)
        
    def activate_highlight(self):
        """啟動螢光筆模式（單次操作）"""
        self.deactivate_all_modes()
        self.canvas.pending_highlight = True
        self.statusBar().showMessage("請用滑鼠框選要標記的區域，完成後可拖曳移動，按 Delete 刪除", 5000)
            
    def activate_textbox(self):
        """啟動文字框模式（單次操作）"""
        self.deactivate_all_modes()
        self.canvas.pending_textbox = True
        self.statusBar().showMessage("請點擊要新增文字框的位置，雙擊編輯，拖曳移動，按 Delete 刪除", 5000)
    
    def deactivate_all_modes(self):
        """關閉所有模式"""
        self.canvas.pending_highlight = False
        self.canvas.pending_textbox = False
            
    def open_file(self):
        """開啟PDF檔案"""
        if not self.check_save_before_close():
            return
            
        file_path, _ = QFileDialog.getOpenFileName(
            self, "開啟PDF", "", "PDF Files (*.pdf)"
        )
        
        if file_path:
            try:
                self.pdf_document = fitz.open(file_path)
                self.file_path = file_path
                self.is_dirty = False
                self.load_pages()
                self.display_current_page()
            except Exception as e:
                QMessageBox.critical(self, "錯誤", f"無法開啟檔案：{str(e)}")
                
    def load_pages(self):
        """載入所有頁面縮圖到列表"""
        self.page_list.clear()
        
        for i in range(len(self.pdf_document)):
            item = QListWidgetItem(f"第 {i+1} 頁")
            self.page_list.addItem(item)
            
        if len(self.pdf_document) > 0:
            self.page_list.setCurrentRow(0)
            
    def on_page_selected(self, item):
        """當使用者選擇頁面時"""
        # 切換前先儲存當前頁面的編輯內容
        if self.pdf_document and 0 <= self.current_page_index < len(self.pdf_document):
            current_page = self.pdf_document[self.current_page_index]
            self.canvas.save_current_edits(current_page)
            self.is_dirty = True
            
        self.current_page_index = self.page_list.row(item)
        self.display_current_page()
        
    def display_current_page(self):
        """顯示當前頁面"""
        if self.pdf_document and 0 <= self.current_page_index < len(self.pdf_document):
            page = self.pdf_document[self.current_page_index]
            
            # 渲染為圖片 (較高解析度)
            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat)
            
            self.canvas.display_page(pix)
            
    def delete_page(self):
        """刪除當前選中的頁面"""
        if not self.pdf_document:
            return
            
        if len(self.pdf_document) <= 1:
            QMessageBox.warning(self, "警告", "無法刪除唯一頁面")
            return
            
        reply = QMessageBox.question(
            self, "確認", 
            f"確定要刪除第 {self.current_page_index + 1} 頁嗎？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.pdf_document.delete_page(self.current_page_index)
            self.is_dirty = True
            
            # 更新列表
            if self.current_page_index >= len(self.pdf_document):
                self.current_page_index = len(self.pdf_document) - 1
                
            self.load_pages()
            self.display_current_page()
            
    def merge_pdf(self):
        """合併另一個PDF檔案"""
        if not self.pdf_document:
            QMessageBox.warning(self, "警告", "請先開啟一個PDF檔案")
            return
            
        file_path, _ = QFileDialog.getOpenFileName(
            self, "選擇要合併的PDF", "", "PDF Files (*.pdf)"
        )
        
        if file_path:
            try:
                merge_doc = fitz.open(file_path)
                self.pdf_document.insert_pdf(merge_doc)
                merge_doc.close()
                
                self.is_dirty = True
                self.load_pages()
                QMessageBox.information(self, "成功", "PDF已合併")
            except Exception as e:
                QMessageBox.critical(self, "錯誤", f"無法合併PDF：{str(e)}")
                
    def save_file(self):
        """儲存檔案"""
        if not self.pdf_document:
            return
            
        if not self.file_path:
            self.save_as_file()
            return
            
        try:
            # 儲存前先寫入當前頁面的編輯內容
            if self.pdf_document and 0 <= self.current_page_index < len(self.pdf_document):
                current_page = self.pdf_document[self.current_page_index]
                self.canvas.save_current_edits(current_page)
            
            self.pdf_document.save(self.file_path, incremental=True, encryption=fitz.PDF_ENCRYPT_KEEP)
            self.is_dirty = False
            
            # 重新顯示頁面（因為內容變成了圖片的一部分）
            self.display_current_page()
            
            QMessageBox.information(self, "成功", "檔案已儲存")
        except Exception as e:
            QMessageBox.critical(self, "錯誤", f"無法儲存檔案：{str(e)}")
            
    def save_as_file(self):
        """另存新檔"""
        if not self.pdf_document:
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "另存新檔", "", "PDF Files (*.pdf)"
        )
        
        if file_path:
            try:
                # 儲存前先寫入當前頁面的編輯內容
                if self.pdf_document and 0 <= self.current_page_index < len(self.pdf_document):
                    current_page = self.pdf_document[self.current_page_index]
                    self.canvas.save_current_edits(current_page)
                
                self.pdf_document.save(file_path)
                self.file_path = file_path
                self.is_dirty = False
                
                # 重新顯示頁面（因為內容變成了圖片的一部分）
                self.display_current_page()
                
                QMessageBox.information(self, "成功", "檔案已儲存")
            except Exception as e:
                QMessageBox.critical(self, "錯誤", f"無法儲存檔案：{str(e)}")
                
    def check_save_before_close(self):
        """關閉前檢查是否需要儲存"""
        if self.is_dirty:
            reply = QMessageBox.question(
                self, "未儲存的變更",
                "檔案已修改但未儲存，是否儲存？",
                QMessageBox.StandardButton.Save |
                QMessageBox.StandardButton.Discard |
                QMessageBox.StandardButton.Cancel
            )
            
            if reply == QMessageBox.StandardButton.Save:
                self.save_file()
                return True
            elif reply == QMessageBox.StandardButton.Cancel:
                return False
                
        return True
        
    def closeEvent(self, event):
        """視窗關閉事件"""
        if self.check_save_before_close():
            if self.pdf_document:
                self.pdf_document.close()
            event.accept()
        else:
            event.ignore()


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
