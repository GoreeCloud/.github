"""Offline comparison contracts; real PNG tests require Pillow."""
import contextlib
import hashlib
import importlib.util
import io
import json
import pathlib
import runpy
import tempfile
import unittest
SCRIPT = pathlib.Path(__file__).resolve().parents[1]/"scripts/gc-visual-compare"
MOD = runpy.run_path(str(SCRIPT))
PIL = importlib.util.find_spec("PIL") is not None

class InputContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.file = self.root/"fixture"
        self.file.write_bytes(b"synthetic")
        self.digest = hashlib.sha256(b"synthetic").hexdigest()
    def test_verified_bytes(self):
        self.assertEqual(MOD["read_verified"](self.file,self.digest),b"synthetic")
    def test_mismatched_hash(self):
        with self.assertRaises(ValueError):
            MOD["read_verified"](self.file,"0"*64)
    def test_malformed_hash(self):
        with self.assertRaises(ValueError):
            MOD["read_verified"](self.file,"no")
    def test_symlink_rejected(self):
        link=self.root/"link"; link.symlink_to(self.file)
        with self.assertRaises(OSError):
            MOD["read_verified"](link,self.digest)
    def test_directory_rejected(self):
        with self.assertRaises(ValueError):
            MOD["read_verified"](self.root,self.digest)
    def test_empty_file_rejected(self):
        self.file.write_bytes(b"")
        with self.assertRaises(ValueError):
            MOD["read_verified"](self.file,hashlib.sha256(b"").hexdigest())
    def test_oversize_rejected(self):
        with self.file.open("wb") as stream:
            stream.truncate(MOD["MAX_BYTES"]+1)
        with self.assertRaises(ValueError):
            MOD["read_verified"](self.file,self.digest)
    def test_error_receipt_does_not_print_path(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            code=MOD["main"]([str(self.file),str(self.file),"--baseline-sha256","0"*64,"--candidate-sha256",self.digest])
        self.assertEqual(code,2)
        self.assertEqual(json.loads(out.getvalue())["status"],"invalid")
        self.assertNotIn(str(self.root),out.getvalue())

@unittest.skipUnless(PIL,"Pillow unavailable; real decoder tests require local qualification")
class ImageContract(unittest.TestCase):
    def png(self,mode="RGBA",size=(16,16),edit=None):
        from PIL import Image
        with Image.new(mode,size,"white") as image:
            if edit: image.putpixel(*edit)
            with io.BytesIO() as buffer:
                image.save(buffer,format="PNG")
                return buffer.getvalue()
    def test_identical(self):
        data=self.png()
        self.assertEqual(MOD["compare"](data,data)["changed_pixels"],0)
    def test_single_pixel(self):
        result=MOD["compare"](self.png(),self.png(edit=((4,5),(0,0,0,255))))
        self.assertEqual(result["changed_pixels"],1)
        self.assertEqual(result["changed_bounds"],[4,5,5,6])
        self.assertEqual(result["max_channel_delta"],255)
    def test_alpha_only_change(self):
        result=MOD["compare"](self.png(),self.png(edit=((4,5),(255,255,255,0))))
        self.assertEqual(result["changed_pixels"],1)
    def test_rgb_rgba_equivalent(self):
        self.assertEqual(MOD["compare"](self.png("RGB"),self.png())["changed_pixels"],0)
    def test_viewport_mismatch(self):
        with self.assertRaises(ValueError):
            MOD["compare"](self.png(),self.png(size=(17,16)))
    def test_invalid_png(self):
        with self.assertRaises(OSError):
            MOD["compare"](self.png(),b"not png")
    def test_pixel_bound(self):
        with self.assertRaises(ValueError):
            MOD["compare"](self.png(size=(4000,2001)),self.png())
    def test_cli_changed(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=pathlib.Path(t)/"a.png",pathlib.Path(t)/"b.png"
            a.write_bytes(self.png()); b.write_bytes(self.png(edit=((0,0),(0,0,0,255))))
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                status=MOD["main"]([str(a),str(b),"--baseline-sha256",hashlib.sha256(a.read_bytes()).hexdigest(),"--candidate-sha256",hashlib.sha256(b.read_bytes()).hexdigest()])
            self.assertEqual(status,1)
            self.assertEqual(json.loads(out.getvalue())["changed_pixels"],1)
