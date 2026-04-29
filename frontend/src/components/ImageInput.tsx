import { useEffect, useRef, type ChangeEvent, type ClipboardEvent as ReactClipboardEvent } from 'react'

type Props = {
  loading: boolean
  onFileSelected: (file: File) => Promise<void>
}

function pastedBlobToFile(blob: Blob): File {
  const ext = blob.type.split('/')[1] || 'png'
  return new File([blob], `pasted-image.${ext}`, { type: blob.type })
}

export function ImageInput({ loading, onFileSelected }: Props) {
  const inputRef = useRef<HTMLInputElement | null>(null)
  const pasteZoneRef = useRef<HTMLDivElement | null>(null)

  const extractImageFromClipboardItems = (items: DataTransferItemList): File | null => {
    for (const item of Array.from(items)) {
      if (!item.type.startsWith('image/')) continue
      const blob = item.getAsFile()
      if (!blob) continue
      return pastedBlobToFile(blob)
    }
    return null
  }

  const handlePickClick = () => {
    inputRef.current?.click()
  }

  const handleFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return
    await onFileSelected(file)
    event.target.value = ''
  }

  const handlePaste = async (event: ReactClipboardEvent<HTMLDivElement>) => {
    const file = extractImageFromClipboardItems(event.clipboardData.items)
    if (!file) return
    event.preventDefault()
    await onFileSelected(file)
  }

  useEffect(() => {
    const handleWindowPaste = async (event: ClipboardEvent) => {
      if (loading) return
      const data = event.clipboardData
      if (!data) return
      const file = extractImageFromClipboardItems(data.items)
      if (!file) return
      event.preventDefault()
      await onFileSelected(file)
    }

    window.addEventListener('paste', handleWindowPaste)
    return () => window.removeEventListener('paste', handleWindowPaste)
  }, [loading, onFileSelected])

  return (
    <section className="panel">
      <h2>上传或粘贴图片</h2>
      <div
        ref={pasteZoneRef}
        className="paste-zone"
        onPaste={handlePaste}
        onClick={() => pasteZoneRef.current?.focus()}
        tabIndex={0}
      >
        <p>可直接粘贴截图（Ctrl/Cmd+V），无需先点输入框</p>
        <button type="button" onClick={handlePickClick} disabled={loading}>
          {loading ? '识别中...' : '选择图片文件'}
        </button>
        <input
          ref={inputRef}
          type="file"
          accept="image/png,image/jpeg,image/webp"
          onChange={handleFileChange}
          hidden
        />
      </div>
    </section>
  )
}
