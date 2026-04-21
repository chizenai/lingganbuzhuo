import sys
import os
from datetime import datetime
from typing import List, Dict, Optional, Callable
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QFrame, QScrollArea,
    QMenu, QSystemTrayIcon, QMessageBox, QSizePolicy, QSpacerItem
)
from PyQt6.QtCore import Qt, QSize, QPoint, pyqtSignal, QTimer, QEvent
from PyQt6.QtGui import (
    QPainter, QColor, QPainterPath, QAction, QIcon, 
    QKeySequence, QShortcut, QCursor
)

from database import Database
from hotkey import HotkeyManager


class TagWidget(QWidget):
    remove_clicked = pyqtSignal(str)
    
    def __init__(self, tag_name: str, show_close: bool = True):
        super().__init__()
        self.tag_name = tag_name
        self.show_close = show_close
        self._init_ui()
    
    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(4)
        
        label = QLabel(f"#{self.tag_name}")
        label.setStyleSheet("""
            QLabel {
                color: #eaeaea;
                font-size: 12px;
            }
        """)
        layout.addWidget(label)
        
        if self.show_close:
            close_btn = QPushButton("×")
            close_btn.setFixedSize(16, 16)
            close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            close_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #a0a0a0;
                    border: none;
                    border-radius: 8px;
                    font-size: 14px;
                    font-weight: bold;
                    padding: 0px;
                }
                QPushButton:hover {
                    background-color: #e94560;
                    color: white;
                }
            """)
            close_btn.clicked.connect(lambda: self.remove_clicked.emit(self.tag_name))
            layout.addWidget(close_btn)
        
        self.setStyleSheet("""
            TagWidget {
                background-color: #0f3460;
                border: 1px solid #2a2a4a;
                border-radius: 16px;
            }
        """)
        self.setMaximumHeight(28)


class TagInputWidget(QWidget):
    tag_added = pyqtSignal(str)
    tag_removed = pyqtSignal(str)
    
    def __init__(self, all_tags: List[Dict] = None):
        super().__init__()
        self.all_tags = all_tags or []
        self.current_tags: List[str] = []
        self._init_ui()
    
    def _init_ui(self):
        self.setStyleSheet("""
            TagInputWidget {
                background-color: transparent;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        
        self.tags_container = QHBoxLayout()
        self.tags_container.setSpacing(6)
        self.tags_container.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self.tags_container)
        
        self.tag_input = QLineEdit()
        self.tag_input.setPlaceholderText("添加标签 (回车确认)...")
        self.tag_input.setMinimumWidth(100)
        self.tag_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.tag_input.setStyleSheet("""
            QLineEdit {
                background-color: transparent;
                border: none;
                color: #eaeaea;
                font-size: 13px;
                padding: 4px 8px;
            }
            QLineEdit:focus {
                border: none;
            }
        """)
        self.tag_input.returnPressed.connect(self._on_tag_input_enter)
        layout.addWidget(self.tag_input, 1)
    
    def _on_tag_input_enter(self):
        tag_name = self.tag_input.text().strip().lower()
        if tag_name and tag_name not in self.current_tags:
            self.add_tag(tag_name)
        self.tag_input.clear()
    
    def add_tag(self, tag_name: str):
        tag_name = tag_name.lower()
        if tag_name not in self.current_tags:
            self.current_tags.append(tag_name)
            self.tag_added.emit(tag_name)
            self._refresh_tags_display()
    
    def remove_tag(self, tag_name: str):
        if tag_name in self.current_tags:
            self.current_tags.remove(tag_name)
            self.tag_removed.emit(tag_name)
            self._refresh_tags_display()
    
    def _refresh_tags_display(self):
        while self.tags_container.count():
            item = self.tags_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        for tag_name in self.current_tags:
            tag_widget = TagWidget(tag_name, show_close=True)
            tag_widget.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            tag_widget.remove_clicked.connect(self.remove_tag)
            self.tags_container.addWidget(tag_widget)
    
    def set_tags(self, tags: List[str]):
        self.current_tags = [t.lower() for t in tags]
        self._refresh_tags_display()
    
    def get_tags(self) -> List[str]:
        return self.current_tags.copy()
    
    def set_all_tags(self, all_tags: List[Dict]):
        self.all_tags = all_tags


class NoteInputWidget(QFrame):
    note_saved = pyqtSignal()
    
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self._init_ui()
    
    def _init_ui(self):
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            NoteInputWidget {
                background-color: #16213e;
                border: 1px solid #2a2a4a;
                border-radius: 12px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        self.content_input = QTextEdit()
        self.content_input.setPlaceholderText("在这里记下你的灵感... (Ctrl+Enter 保存)")
        self.content_input.setMinimumHeight(80)
        self.content_input.setStyleSheet("""
            QTextEdit {
                background-color: #1a1a2e;
                border: 1px solid #2a2a4a;
                border-radius: 8px;
                color: #eaeaea;
                font-size: 14px;
                padding: 12px;
            }
            QTextEdit:focus {
                border-color: #e94560;
            }
        """)
        layout.addWidget(self.content_input)
        
        self.tag_input = TagInputWidget()
        layout.addWidget(self.tag_input)
        
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(8)
        
        spacer = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        buttons_layout.addItem(spacer)
        
        clear_btn = QPushButton("清空")
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #0f3460;
                color: #eaeaea;
                border: 1px solid #2a2a4a;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #2a2a4a;
            }
        """)
        clear_btn.clicked.connect(self._clear_input)
        buttons_layout.addWidget(clear_btn)
        
        save_btn = QPushButton("保存")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #e94560;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #ff6b81;
            }
        """)
        save_btn.clicked.connect(self._save_note)
        buttons_layout.addWidget(save_btn)
        
        layout.addLayout(buttons_layout)
        
        save_shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        save_shortcut.activated.connect(self._save_note)
    
    def _clear_input(self):
        self.content_input.clear()
        self.tag_input.set_tags([])
    
    def _save_note(self):
        content = self.content_input.toPlainText().strip()
        if content:
            tags = self.tag_input.get_tags()
            self.db.create_note(content, tags)
            self._clear_input()
            self.note_saved.emit()
    
    def refresh_tags(self, all_tags: List[Dict]):
        self.tag_input.set_all_tags(all_tags)


class NoteItemWidget(QFrame):
    note_edited = pyqtSignal()
    note_deleted = pyqtSignal()
    
    def __init__(self, note_data: Dict, db: Database, all_tags: List[Dict]):
        super().__init__()
        self.note_data = note_data
        self.db = db
        self.all_tags = all_tags
        self.is_editing = False
        self._init_ui()
    
    def _init_ui(self):
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("""
            NoteItemWidget {
                background-color: #16213e;
                border: 1px solid #2a2a4a;
                border-radius: 12px;
            }
            NoteItemWidget:hover {
                border-color: #e94560;
            }
        """)
        
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(16, 16, 16, 16)
        self.main_layout.setSpacing(8)
        
        self._display_view()
    
    def _format_time(self, time_str: str) -> str:
        try:
            if 'T' in time_str:
                dt = datetime.fromisoformat(time_str)
            else:
                dt = datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S')
            
            now = datetime.now()
            diff = now - dt
            
            if diff.days == 0:
                if diff.seconds < 60:
                    return "刚刚"
                elif diff.seconds < 3600:
                    return f"{diff.seconds // 60}分钟前"
                else:
                    return f"{diff.seconds // 3600}小时前"
            elif diff.days == 1:
                return "昨天"
            elif diff.days < 7:
                return f"{diff.days}天前"
            else:
                return dt.strftime("%m月%d日")
        except:
            return time_str
    
    def _display_view(self):
        self._clear_layout()
        
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)
        
        time_str = self.note_data['note']['updated_at']
        time_label = QLabel(self._format_time(time_str))
        time_label.setStyleSheet("""
            QLabel {
                color: #a0a0a0;
                font-size: 11px;
            }
        """)
        header_layout.addWidget(time_label)
        
        spacer = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        header_layout.addItem(spacer)
        
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(4)
        
        edit_btn = QPushButton("✏️")
        edit_btn.setFixedSize(28, 28)
        edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #a0a0a0;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #0f3460;
                color: #eaeaea;
            }
        """)
        edit_btn.clicked.connect(self._start_editing)
        actions_layout.addWidget(edit_btn)
        
        delete_btn = QPushButton("🗑️")
        delete_btn.setFixedSize(28, 28)
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #a0a0a0;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #e94560;
                color: white;
            }
        """)
        delete_btn.clicked.connect(self._delete_note)
        actions_layout.addWidget(delete_btn)
        
        header_layout.addLayout(actions_layout)
        
        self.main_layout.addLayout(header_layout)
        
        content_label = QLabel(self.note_data['note']['content'])
        content_label.setWordWrap(True)
        content_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        content_label.setStyleSheet("""
            QLabel {
                color: #eaeaea;
                font-size: 14px;
            }
        """)
        self.main_layout.addWidget(content_label)
        
        if self.note_data['tags']:
            tags_layout = QHBoxLayout()
            tags_layout.setSpacing(6)
            
            for tag in self.note_data['tags']:
                tag_widget = TagWidget(tag['name'], show_close=False)
                tags_layout.addWidget(tag_widget)
            
            spacer = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            tags_layout.addItem(spacer)
            
            self.main_layout.addLayout(tags_layout)
    
    def _clear_layout(self):
        for i in reversed(range(self.main_layout.count())):
            item = self.main_layout.takeAt(i)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout_recursive(item.layout())
    
    def _clear_layout_recursive(self, layout):
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout_recursive(item.layout())
    
    def _start_editing(self):
        self.is_editing = True
        self._clear_layout()
        
        edit_frame = QFrame()
        edit_frame.setStyleSheet("""
            QFrame {
                background-color: #1a1a2e;
                border: 1px solid #2a2a4a;
                border-radius: 8px;
            }
        """)
        edit_layout = QVBoxLayout(edit_frame)
        edit_layout.setContentsMargins(12, 12, 12, 12)
        edit_layout.setSpacing(12)
        
        self.edit_content = QTextEdit()
        self.edit_content.setText(self.note_data['note']['content'])
        self.edit_content.setMinimumHeight(80)
        self.edit_content.setStyleSheet("""
            QTextEdit {
                background-color: #16213e;
                border: 1px solid #2a2a4a;
                border-radius: 8px;
                color: #eaeaea;
                font-size: 14px;
                padding: 12px;
            }
            QTextEdit:focus {
                border-color: #e94560;
            }
        """)
        edit_layout.addWidget(self.edit_content)
        
        current_tags = [t['name'] for t in self.note_data['tags']]
        self.edit_tags = TagInputWidget(self.all_tags)
        self.edit_tags.set_tags(current_tags)
        edit_layout.addWidget(self.edit_tags)
        
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(8)
        
        spacer = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        buttons_layout.addItem(spacer)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #0f3460;
                color: #eaeaea;
                border: 1px solid #2a2a4a;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #2a2a4a;
            }
        """)
        cancel_btn.clicked.connect(self._cancel_editing)
        buttons_layout.addWidget(cancel_btn)
        
        save_btn = QPushButton("保存")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #e94560;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #ff6b81;
            }
        """)
        save_btn.clicked.connect(self._save_editing)
        buttons_layout.addWidget(save_btn)
        
        edit_layout.addLayout(buttons_layout)
        
        self.main_layout.addWidget(edit_frame)
    
    def _cancel_editing(self):
        self.is_editing = False
        self._display_view()
    
    def _save_editing(self):
        content = self.edit_content.toPlainText().strip()
        if content:
            tags = self.edit_tags.get_tags()
            note_id = self.note_data['note']['id']
            result = self.db.update_note(note_id, content, tags)
            if result:
                self.note_data = result
                self.is_editing = False
                self._display_view()
                self.note_edited.emit()
    
    def _delete_note(self):
        reply = QMessageBox.question(
            self, 
            "确认删除",
            "确定要删除这条笔记吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            note_id = self.note_data['note']['id']
            if self.db.delete_note(note_id):
                self.note_deleted.emit()


class SearchBarWidget(QFrame):
    search_changed = pyqtSignal(str, list)
    
    def __init__(self, all_tags: List[Dict]):
        super().__init__()
        self.all_tags = all_tags
        self.current_filter_tags: List[str] = []
        self._init_ui()
    
    def _init_ui(self):
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("SearchBarWidget { background-color: transparent; }")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索笔记内容...")
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #16213e;
                border: 1px solid #2a2a4a;
                border-radius: 8px;
                color: #eaeaea;
                font-size: 14px;
                padding: 12px 16px;
            }
            QLineEdit:focus {
                border-color: #e94560;
            }
        """)
        self.search_input.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.search_input)
        
        tag_filter_layout = QHBoxLayout()
        tag_filter_layout.setSpacing(6)
        
        filter_label = QLabel("标签筛选:")
        filter_label.setStyleSheet("""
            QLabel {
                color: #a0a0a0;
                font-size: 12px;
            }
        """)
        tag_filter_layout.addWidget(filter_label)
        
        self.tag_filter = TagInputWidget(self.all_tags)
        self.tag_filter.tag_added.connect(self._on_tag_changed)
        self.tag_filter.tag_removed.connect(self._on_tag_changed)
        tag_filter_layout.addWidget(self.tag_filter)
        
        spacer = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        tag_filter_layout.addItem(spacer)
        
        layout.addLayout(tag_filter_layout)
    
    def _on_search_changed(self, text: str):
        self.search_changed.emit(text, self.current_filter_tags)
    
    def _on_tag_changed(self, _=None):
        self.current_filter_tags = self.tag_filter.get_tags()
        self.search_changed.emit(self.search_input.text(), self.current_filter_tags)
    
    def refresh_tags(self, all_tags: List[Dict]):
        self.all_tags = all_tags
        self.tag_filter.set_all_tags(all_tags)


class NotesListWidget(QScrollArea):
    note_deleted = pyqtSignal()
    note_edited = pyqtSignal()
    
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.notes: List[Dict] = []
        self.all_tags: List[Dict] = []
        self._init_ui()
    
    def _init_ui(self):
        self.setWidgetResizable(True)
        self.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background-color: #2a2a4a;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background-color: #0f3460;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #e94560;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        self.container = QWidget()
        self.container.setStyleSheet("""
            QWidget {
                background-color: transparent;
            }
        """)
        
        self.layout = QVBoxLayout(self.container)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(12)
        
        spacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        self.layout.addItem(spacer)
        
        self.setWidget(self.container)
    
    def set_notes(self, notes: List[Dict], all_tags: List[Dict]):
        self.notes = notes
        self.all_tags = all_tags
        self._refresh_display()
    
    def _refresh_display(self):
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.spacerItem():
                pass
        
        if not self.notes:
            empty_widget = QWidget()
            empty_layout = QVBoxLayout(empty_widget)
            empty_layout.setContentsMargins(0, 40, 0, 0)
            empty_layout.setSpacing(16)
            empty_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            
            icon_label = QLabel("📝")
            icon_label.setStyleSheet("font-size: 48px;")
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_layout.addWidget(icon_label)
            
            text_label = QLabel("还没有笔记")
            text_label.setStyleSheet("color: #a0a0a0; font-size: 14px;")
            text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_layout.addWidget(text_label)
            
            hint_label = QLabel("在上方输入框开始记录你的灵感吧")
            hint_label.setStyleSheet("color: #a0a0a0; font-size: 12px; opacity: 0.7;")
            hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_layout.addWidget(hint_label)
            
            self.layout.addWidget(empty_widget)
        else:
            for note_data in self.notes:
                note_widget = NoteItemWidget(note_data, self.db, self.all_tags)
                note_widget.note_deleted.connect(self._on_note_deleted)
                note_widget.note_edited.connect(self._on_note_edited)
                self.layout.addWidget(note_widget)
        
        spacer = QSpacerItem(20, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        self.layout.addItem(spacer)
    
    def _on_note_deleted(self):
        self.note_deleted.emit()
    
    def _on_note_edited(self):
        self.note_edited.emit()


class TitleBarWidget(QFrame):
    close_clicked = pyqtSignal()
    
    def __init__(self, title: str = "灵感笔记"):
        super().__init__()
        self.title = title
        self._init_ui()
    
    def _init_ui(self):
        self.setFixedHeight(36)
        self.setStyleSheet("""
            TitleBarWidget {
                background-color: #16213e;
                border-bottom: 1px solid #2a2a4a;
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(8)
        
        title_label = QLabel(self.title)
        title_label.setStyleSheet("""
            QLabel {
                color: #eaeaea;
                font-size: 14px;
                font-weight: bold;
            }
        """)
        layout.addWidget(title_label)
        
        spacer = QSpacerItem(20, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout.addItem(spacer)
        
        hint_layout = QHBoxLayout()
        hint_layout.setSpacing(6)
        hint_layout.setContentsMargins(0, 2, 0, 2)
        
        hint_text1 = QLabel("按")
        hint_text1.setStyleSheet("color: #a0a0a0; font-size: 12px;")
        hint_layout.addWidget(hint_text1)
        
        hint_key1 = QLabel("Ctrl")
        hint_key1.setMinimumHeight(20)
        hint_key1.setStyleSheet("""
            QLabel {
                background-color: #0f3460;
                color: #eaeaea;
                border: 1px solid #2a2a4a;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 12px;
            }
        """)
        hint_layout.addWidget(hint_key1)
        
        hint_plus1 = QLabel("+")
        hint_plus1.setStyleSheet("color: #a0a0a0; font-size: 12px;")
        hint_layout.addWidget(hint_plus1)
        
        hint_key2 = QLabel("Shift")
        hint_key2.setMinimumHeight(20)
        hint_key2.setStyleSheet("""
            QLabel {
                background-color: #0f3460;
                color: #eaeaea;
                border: 1px solid #2a2a4a;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 12px;
            }
        """)
        hint_layout.addWidget(hint_key2)
        
        hint_plus2 = QLabel("+")
        hint_plus2.setStyleSheet("color: #a0a0a0; font-size: 12px;")
        hint_layout.addWidget(hint_plus2)
        
        hint_key3 = QLabel("Space")
        hint_key3.setMinimumHeight(20)
        hint_key3.setStyleSheet("""
            QLabel {
                background-color: #0f3460;
                color: #eaeaea;
                border: 1px solid #2a2a4a;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 12px;
            }
        """)
        hint_layout.addWidget(hint_key3)
        
        hint_text2 = QLabel("切换")
        hint_text2.setStyleSheet("color: #a0a0a0; font-size: 12px;")
        hint_layout.addWidget(hint_text2)
        
        layout.addLayout(hint_layout)
        
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(24, 24)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #a0a0a0;
                border: none;
                border-radius: 4px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e94560;
                color: white;
            }
        """)
        close_btn.clicked.connect(self.close_clicked.emit)
        layout.addWidget(close_btn)


class MainWindow(QMainWindow):
    def __init__(self, db: Database, hotkey_manager: HotkeyManager):
        super().__init__()
        self.db = db
        self.hotkey_manager = hotkey_manager
        self._init_ui()
        self._setup_tray()
    
    def _init_ui(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(600, 550)
        
        self.central_widget = QWidget()
        self.central_widget.setStyleSheet("""
            QWidget {
                background-color: transparent;
            }
        """)
        self.setCentralWidget(self.central_widget)
        
        layout = QVBoxLayout(self.central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        self.title_bar = TitleBarWidget("灵感笔记")
        self.title_bar.close_clicked.connect(self.hide_window)
        layout.addWidget(self.title_bar)
        
        content_widget = QWidget()
        content_widget.setStyleSheet("""
            QWidget {
                background-color: #1a1a2e;
                border-bottom-left-radius: 12px;
                border-bottom-right-radius: 12px;
            }
        """)
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(16, 16, 16, 16)
        content_layout.setSpacing(16)
        
        all_tags = self.db.get_all_tags()
        
        self.search_bar = SearchBarWidget(all_tags)
        self.search_bar.search_changed.connect(self._on_search_changed)
        content_layout.addWidget(self.search_bar)
        
        self.note_input = NoteInputWidget(self.db)
        self.note_input.note_saved.connect(self._on_note_saved)
        content_layout.addWidget(self.note_input)
        
        self.notes_list = NotesListWidget(self.db)
        self.notes_list.note_deleted.connect(self._refresh_data)
        self.notes_list.note_edited.connect(self._refresh_data)
        content_layout.addWidget(self.notes_list)
        
        layout.addWidget(content_widget)
        
        self._refresh_data()
    
    def _setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        
        try:
            self.tray_icon.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_FileDialogContentsView))
        except:
            pass
        
        tray_menu = QMenu()
        
        show_action = QAction("显示", self)
        show_action.triggered.connect(self.show_window)
        tray_menu.addAction(show_action)
        
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self._quit_app)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()
    
    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_window()
    
    def _quit_app(self):
        self.hotkey_manager.unregister_all()
        QApplication.quit()
    
    def closeEvent(self, event):
        event.ignore()
        self.hide_window()
    
    def show_window(self):
        self.show()
        self.raise_()
        self.activateWindow()
    
    def hide_window(self):
        self.hide()
    
    def toggle_window(self):
        if self.isVisible():
            self.hide_window()
        else:
            self.show_window()
    
    def _refresh_data(self):
        all_tags = self.db.get_all_tags()
        notes = self.db.get_all_notes()
        
        self.note_input.refresh_tags(all_tags)
        self.search_bar.refresh_tags(all_tags)
        self.notes_list.set_notes(notes, all_tags)
    
    def _on_note_saved(self):
        self._refresh_data()
    
    def _on_search_changed(self, query: str, tags: List[str]):
        all_tags = self.db.get_all_tags()
        
        if query or tags:
            notes = self.db.search_notes(query, tags)
        else:
            notes = self.db.get_all_notes()
        
        self.notes_list.set_notes(notes, all_tags)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
    
    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_pos)
            event.accept()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    app.setStyleSheet("""
        QToolTip {
            background-color: #16213e;
            color: #eaeaea;
            border: 1px solid #2a2a4a;
            border-radius: 4px;
            padding: 4px 8px;
        }
    """)
    
    db = Database()
    hotkey_manager = HotkeyManager()
    
    window = MainWindow(db, hotkey_manager)
    
    def on_hotkey():
        window.toggle_window()
    
    hotkey_manager.register_toggle_hotkey(on_hotkey)
    
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
