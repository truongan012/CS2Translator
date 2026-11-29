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