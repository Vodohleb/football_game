import { ImageIcon, Upload } from 'lucide-react';
import { useRef, useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { adminService } from '@/services/adminService';
import { notify } from '@/stores/notificationStore';
import { errorMessage } from '@/utils/errors';

interface ImageUploadFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
}

export function ImageUploadField({
  label,
  value,
  onChange,
}: ImageUploadFieldProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [uploading, setUploading] = useState(false);

  const upload = async (file: File) => {
    setUploading(true);
    try {
      const result = await adminService.uploadImage(file);
      onChange(result.url);
      notify.success('Изображение загружено');
    } catch (error) {
      notify.error('Не удалось загрузить изображение', errorMessage(error));
    } finally {
      setUploading(false);
      if (inputRef.current) {
        inputRef.current.value = '';
      }
    }
  };

  return (
    <div className="space-y-2">
      <Input
        label={label}
        value={value}
        placeholder="/media/... или https://..."
        onChange={(event) => onChange(event.target.value)}
      />
      <div className="flex items-center gap-3">
        {value ? (
          <img
            src={value}
            alt=""
            className="h-14 w-14 rounded-xl border border-border object-cover"
          />
        ) : (
          <span className="flex h-14 w-14 items-center justify-center rounded-xl border border-dashed border-border text-text-muted">
            <ImageIcon className="h-5 w-5" />
          </span>
        )}
        <input
          ref={inputRef}
          type="file"
          accept="image/png,image/jpeg,image/webp,image/gif"
          className="hidden"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) {
              void upload(file);
            }
          }}
        />
        <Button
          type="button"
          size="sm"
          variant="secondary"
          loading={uploading}
          leftIcon={<Upload className="h-3.5 w-3.5" />}
          onClick={() => inputRef.current?.click()}
        >
          Загрузить файл
        </Button>
      </div>
    </div>
  );
}
