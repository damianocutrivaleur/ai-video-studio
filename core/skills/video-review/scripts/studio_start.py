"""Interactive project builder. Run with the same Python environment as studio.py."""
from pathlib import Path
from argparse import Namespace
from tkinter import Tk, filedialog, simpledialog, messagebox
import shutil
import webbrowser

def start():
    ui=Tk()
    ui.withdraw()
    try:
        from studio import build
        if not all(shutil.which(k) for k in ('ffmpeg','ffprobe')):
            raise RuntimeError('Installa FFmpeg e ffprobe e riapri il programma.')
        selected=filedialog.askdirectory(title='Cartella sorgente con MP4 oppure sottocartelle per video')
        if not selected:return
        src=Path(selected)
        structured=any(src.glob('*/video.mp4'))
        flat=any(f.is_file() and f.suffix.lower()=='.mp4' for f in src.iterdir())
        if structured and flat:
            flat=messagebox.askyesno('Sorgenti','Usare solo gli MP4 nella cartella principale? Scegli No per le sottocartelle con video.mp4.')
        if not structured and not flat:raise ValueError('Nessun MP4 trovato')
        name=simpledialog.askstring('Nuovo progetto','Nome del progetto',initialvalue=src.name)
        if not name:return
        revision=simpledialog.askstring('Versione','Nome della nuova versione',initialvalue='V1')
        if not revision:return
        parent=filedialog.askdirectory(title='Dove creare la nuova cartella di revisione?')
        if not parent:return
        dest=Path(parent)/('Studio-'+''.join(c if c.isalnum() or c in '-_' else '-' for c in name+'-'+revision))
        if dest.exists():raise FileExistsError('Cartella già esistente. Scegli un’altra versione.')
        model=lut=None
        if messagebox.askyesno('Sfondo','Generare le maschere con un modello ONNX locale?'):
            file=filedialog.askopenfilename(filetypes=[('ONNX','*.onnx')])
            if not file:return
            model=Path(file)
        if messagebox.askyesno('Colore','Aggiungere una cartella di LUT .cube 33³?'):
            directory=filedialog.askdirectory()
            if not directory:return
            lut=Path(directory)
        build(Namespace(input=src,output=dest,project=name,version=revision,flat=flat,people=model,luts=lut))
        if messagebox.askyesno('Editor pronto',str(dest)+'\nAprire Editor.html?'):
            webbrowser.open((dest/'Editor.html').as_uri())
    except Exception as error:
        messagebox.showerror('Editor',str(error))
    finally:
        ui.destroy()

if __name__=='__main__':start()
