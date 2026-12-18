# CS2Translator

Các script Python trong `scripts\` hỗ trợ lấy dữ liệu localization của Cities: Skylines II, biên tập bản dịch tiếng Việt và cài kết quả vào game. Các lệnh bên dưới chạy từ thư mục gốc của repository.

## Chuẩn bị

- Python 3.14 trở lên.
- Cài các dependency của project bằng `uv sync` (hoặc cài `openpyxl` và `requests` trong môi trường Python đang dùng).
- Các lệnh `export_json_to_excel.py` và `import_mine_from_excel.py` cần `openpyxl`.
- `ai_translate.py` cần Ollama đang chạy tại `http://localhost:11434` và model `gemma4:e4b` đã có sẵn. File thuật ngữ tùy chọn nằm ở `referrence\glossary.json`.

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
python scripts\translate.py
```

Mặc định, tạo `output\vi.json` từ `input\en.json` và `referrence\vi.json`; key chưa có bản dịch được giữ nguyên giá trị nguồn và ghi vào `logs\missing_vi_keys.json`. Có thể truyền file nguồn và file bản dịch bằng hai tham số vị trí; `--output` và `--missing-output` đổi đường dẫn kết quả. Dùng `--overrides referrence\my_update.json` để ưu tiên các bản dịch cập nhật thủ công hơn file bản dịch tham chiếu.

Để cập nhật các giá trị trong một file đầu ra bằng dữ liệu từ file đầu vào:

```powershell
python scripts\update_translation.py referrence\asset_names_vi.json output\vi.json
```

Mặc định, script chỉ cập nhật những key đã có trong output. Thêm `--add-missing` để chép thêm key mới từ input:

```powershell
python scripts\update_translation.py referrence\asset_names_vi.json output\vi.json --add-missing
```

Để tạo bản dịch bằng Ollama, trước tiên khởi động Ollama và đảm bảo model `gemma4:e4b` đã được tải. Chạy từ thư mục gốc:

```powershell
ollama pull gemma4:e4b
python scripts\ai_translate.py
```

Mặc định script đọc `input\en.json`, ghi kết quả vào `output\vi_ai.json` và nạp glossary từ `referrence\glossary.json` nếu file này tồn tại. Các mặc định được xác định theo vị trí script nên vẫn hoạt động khi chạy lệnh từ thư mục khác. Có thể truyền file nguồn, file đích và glossary khác:

```powershell
python scripts\ai_translate.py input\en.json output\vi_ai.json --glossary referrence\glossary.json --batch-size 10
```

Tham số `--glossary` là tùy chọn; glossary phải là JSON object ánh xạ thuật ngữ nguồn sang bản dịch. Dùng `--batch-size` để đổi số value được gửi đến Ollama trong mỗi lô (mặc định `20`, phải là số nguyên dương). Script giữ nguyên key và bảo toàn token/định dạng cần thiết. Nếu file đích đã có, các key hiện hữu được giữ lại và chỉ dịch key còn thiếu, vì vậy có thể chạy lại để tiếp tục. Kết quả AI được lưu riêng, không tự động thay thế `output\vi.json`; hãy kiểm tra và ghép bản dịch phù hợp trước khi cài. Log đầy đủ và danh sách key lỗi theo từng lần chạy được ghi vào `logs\`.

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

`check_untranslated.py` nhận một file JSON object bất kỳ và ghi các cặp key-value chưa được nhận diện là tiếng Việt vào `logs\untranslated_<tên-file>.json`. Giá trị không phải chuỗi, chuỗi rỗng và chuỗi không có dấu tiếng Việt được giữ lại để kiểm tra:

```powershell
python scripts\check_untranslated.py referrence\cs2lang.json
```

Để kiểm tra key và các cấu trúc định dạng của bản dịch so với file nguồn, chạy:

```powershell
python scripts\check_translation_structure.py input\en.json output\vi_ai.json
```

Script mặc định kiểm tra `input\en.json` và `output\vi_ai.json`, ghi báo cáo chi tiết vào `logs\translation_structure_check.json`. Có thể đổi file báo cáo bằng `--output`. Script phát hiện key thiếu/thừa, value thay đổi kiểu dữ liệu, thứ tự token `__...__`, số đoạn bold Markdown, quan hệ icon-bold và link trái trong cú pháp `<left|right>`.

## Quy trình dịch chuỗi của mod

Sau khi có `input\mod_en.json`, biên tập các bản dịch trong `referrence\mod_vi.json` rồi chạy:

```powershell
python scripts\translate.py input\mod_en.json referrence\mod_vi.json
```

Tạo `output\mod_vi.json` theo các key của `input\mod_en.json`; key đã dịch lấy giá trị từ `referrence\mod_vi.json`, key còn thiếu giữ nguyên tiếng Anh và được liệt kê trong `logs\missing_mod_vi_keys.json`. Có thể bỏ tham số file bản dịch để dùng mặc định `referrence\mod_vi.json`; `--output` và `--missing-output` đổi đường dẫn kết quả.

## Cài bản dịch vào game

Sau khi đã tạo cả `output\vi.json` và `output\mod_vi.json`, chạy:

```powershell
python scripts\install_translation.py
```

Script cài `mod_vi.json` vào `I18NEverywhere\Localization\en-US\mod_vi.json` và `vi.json` vào mod `VietnameseLocalization`. Nếu `vi.json` đích đã tồn tại, script tạo bản sao lưu trước khi thay thế. Có thể đổi thư mục Mods bằng `--mods-path`, hoặc chỉ định file nguồn bằng `--mod-vi` và `--vi`.

## Danh sách script

Các hướng dẫn trên bao gồm toàn bộ script Python hiện hành trong `scripts\`; nội dung trong `scripts\deprecated\` không thuộc quy trình này.
