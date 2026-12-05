1. merge_i18n_json: lấy json từ mod và merge lại
2. `scripts/vi_translate.py`: tạo `output/vi.json` từ `input/en.json`, ưu tiên bản dịch trong `referrence/my_update.json` rồi đến `input/vi.json`; key thiếu và giá trị tiếng Anh được ghi vào `logs/missing_vi_keys.json`
3. mod_translate: dịch các mod từ mod translated json in referrence
4. `scripts/install_translation.py`: cài `output/mod_vi.json` vào
   `I18NEverywhere/Localization/en-US` và `output/vi.json` vào mod
   `VietnameseLocalization`; file `vi.json` hiện có sẽ được sao lưu trước.
   Chạy bằng `python scripts/install_translation.py`.