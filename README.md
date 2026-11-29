## Cập nhật `output/vi.json`

Chạy script với file mặc định `referrence/asset_names_vi.json`:

```powershell
python scripts/update_vi.py
```

Hoặc truyền file JSON khác:

```powershell
python scripts/update_vi.py duong\dan\file.json
```

Nếu `output/vi.json` chưa tồn tại, script sẽ copy `referrence/vi.json` rồi cập nhật
các key/value từ file đầu vào. Có thể chỉ định đường dẫn tham chiếu hoặc đầu ra:

```powershell
python scripts/update_vi.py file.json --reference referrence\vi.json --output output\vi.json
```

## Tạo file dịch thủ công cho mod

Dùng file nguồn và file dịch thủ công:

```powershell
python scripts/manual_translate.py
```

Mặc định, script đọc `input/mod_en.json` và `referrence/my_mod_translated.json`,
rồi ghi kết quả vào `output/mod_vi.json`. Các key có trong file nguồn nhưng không
có trong file dịch thủ công được ghi vào `logs/missing_mod_vi_keys.json`.

Có thể chỉ định file đầu vào và nơi ghi kết quả:

```powershell
python scripts/manual_translate.py input/mod_en.json referrence/my_mod_translated.json --output output/mod_vi.json --missing-output logs/missing_mod_vi_keys.json
```