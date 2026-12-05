# CS2Translator

Các script Python trong `scripts\` hỗ trợ lấy dữ liệu localization của Cities: Skylines II, biên tập bản dịch tiếng Việt và cài kết quả vào game. Các lệnh bên dưới chạy từ thư mục gốc của repository.

## Chuẩn bị

- Python 3.14 trở lên.
- Cài các dependency của project bằng `uv sync` (hoặc cài `openpyxl` và `requests` trong môi trường Python đang dùng).
- Các lệnh `export_json_to_excel.py` và `import_mine_from_excel.py` cần `openpyxl`.
- `ai_translate.py` cần Ollama đang chạy tại `http://localhost:11434` và model `gemma4:e4b` đã có sẵn. File `glossary.json` ở thư mục gốc là tùy chọn.

Trên Windows có thể gọi Python trong virtual environment bằng `.venv\Scripts\python.exe`; ví dụ bên dưới dùng lệnh `python`.

## Quy trình dịch JSON của game

### 1. Lấy JSON localization từ game (khi cần cập nhật dữ liệu nguồn)

```powershell
python scripts\merge_i18n_json.py
```

Đọc các file JSON trong thư mục dữ liệu `I18NEverywhere` của game. Các file có `[A]` được gộp thành `input\en.json`; file có `[M]` được gộp thành `input\mod_en.json`. Script cần tìm thấy nguồn cho cả hai nhóm.

### 2. (Tùy chọn) So sánh bản dịch và chuẩn bị bảng biên tập

Khi cần đối chiếu bản dịch hiện có trong `input\vi.json` với `referrence\cs2lang.json`, chạy:

```powershell
python scripts\compare_cs2lang_vi.py
python scripts\export_json_to_excel.py
```

`compare_cs2lang_vi.py` tạo `differences\vi_only.json`, `differences\cs2lang_only.json` và `differences\value_differences.json`. File so sánh chỉ chứa các key chung có giá trị dịch khác nhau (kèm giá trị tiếng Anh để tham khảo).

`export_json_to_excel.py` chuyển `value_differences.json` thành `differences\value_differences.xlsx` với các cột `key`, `en`, `cs2lang`, `vi`. Để nhập bản dịch do mình biên tập ở bước tiếp theo, thêm cột có tiêu đề chính xác `mine` vào workbook và điền bản dịch cho các key cần thay đổi.

```powershell
python scripts\import_mine_from_excel.py
python scripts\update_cs2lang_from_mine.py
```

`import_mine_from_excel.py` nhập cột `mine` từ workbook vào `differences\value_differences.json`. `update_cs2lang_from_mine.py` dùng giá trị đó để cập nhật `referrence\cs2lang.json`; những key có `mine` khác `vi` được ghi vào `referrence\my_update.json`. Có thể chỉ định file khác bằng `--excel` và `--json` ở lệnh nhập, hoặc `--differences`, `--cs2lang`, `--my-update` ở lệnh cập nhật.

### 3. Tạo JSON tiếng Việt cuối cùng

```powershell
python scripts\vi_translate.py
```

Tạo `output\vi.json` theo thứ tự ưu tiên: `referrence\my_update.json`, sau đó `input\vi.json`; key chưa có bản dịch được giữ nguyên giá trị từ `input\en.json` và ghi vào `logs\missing_vi_keys.json`. Có thể đổi các file đầu vào/đầu ra bằng `--en`, `--vi`, `--my-update`, `--output` và `--missing-output`.

Nếu có một file JSON chứa các bản dịch bổ sung (mặc định là `referrence\asset_names_vi.json`), ghép chúng vào kết quả sau khi tạo `output\vi.json`:

```powershell
python scripts\update_vi.py
```

Script cập nhật hoặc thêm các key từ file đầu vào vào `output\vi.json`. Có thể truyền đường dẫn file đầu vào trực tiếp; `--reference` chỉ được dùng để khởi tạo output nếu `output\vi.json` chưa tồn tại:

```powershell
python scripts\update_vi.py path\to\updates.json
```

Để tạo bản dịch bằng mô hình AI thay vì biên tập thủ công, có thể chạy script riêng này với file nguồn và file đích tùy chọn:

```powershell
python scripts\ai_translate.py input\en.json output\vi_ai.json
```

Script gửi các chuỗi đến Ollama theo lô, giữ nguyên key và cấu trúc token/định dạng cần thiết; nếu file đích đã tồn tại, các key đã có sẽ được giữ lại để tiếp tục chạy. Kết quả không tự động thay thế `output\vi.json`; hãy kiểm tra/ghép bản dịch phù hợp trước khi cài. Log chi tiết và danh sách key lỗi được ghi vào `logs\`.

### 4. Kiểm tra/làm sạch dữ liệu (tùy chọn)

```powershell
python scripts\filter_vi_by_en.py
```

Chỉ giữ trong `input\vi.json` những key có trong `input\en.json`, ghi kết quả vào `logs\vi_filtered.json` và danh sách key còn thiếu vào `logs\keys_missing_in_vi.txt`. Các đường dẫn có thể đổi bằng `--en`, `--vi`, `--output`, `--missing-output`; script không ghi đè file đầu vào.

```powershell
python scripts\sort_json_keys.py input\vi.json
python scripts\sort_json_keys.py input
python scripts\sort_json_keys.py input --recursive
```

Sắp xếp key alphabet trực tiếp trong file JSON; khi truyền thư mục, mặc định chỉ quét thư mục đó, thêm `--recursive` để quét cả thư mục con. Vì script ghi đè file, hãy chọn đúng đường dẫn trước khi chạy.

`check_cs2lang_untranslated.py` là tiện ích kiểm tra heuristic riêng cho `scripts\cs2lang.json` (không phải `referrence\cs2lang.json`). Chạy từ thư mục gốc:

```powershell
python scripts\check_cs2lang_untranslated.py
```

Kết quả `untranslated_cs2lang.json` được ghi ở thư mục hiện hành. Script dùng `langdetect` nếu có; nếu chưa cài, script sẽ thử cài package này.

## Quy trình dịch chuỗi của mod

Sau khi có `input\mod_en.json`, biên tập các bản dịch trong `referrence\mod_translated.json` rồi chạy:

```powershell
python scripts\mod_translate.py
```

Tạo `output\mod_vi.json` theo các key của `input\mod_en.json`; key đã dịch lấy giá trị từ `referrence\mod_translated.json`, key còn thiếu giữ nguyên tiếng Anh và được liệt kê trong `logs\missing_mod_vi_keys.json`. Có thể truyền file nguồn và file dịch thay thế dưới dạng hai tham số vị trí; `--output` và `--missing-output` đổi đường dẫn kết quả.

## Cài bản dịch vào game

Sau khi đã tạo cả `output\vi.json` và `output\mod_vi.json`, chạy:

```powershell
python scripts\install_translation.py
```

Script cài `mod_vi.json` vào `I18NEverywhere\Localization\en-US\mod_vi.json` và `vi.json` vào mod `VietnameseLocalization`. Nếu `vi.json` đích đã tồn tại, script tạo bản sao lưu trước khi thay thế. Có thể đổi thư mục Mods bằng `--mods-path`, hoặc chỉ định file nguồn bằng `--mod-vi` và `--vi`.

## Danh sách script

Các hướng dẫn trên bao gồm toàn bộ script Python hiện hành trong `scripts\`; nội dung trong `scripts\deprecated\` không thuộc quy trình này.
