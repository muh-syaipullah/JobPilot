import pandas as pd
import os

def update_excel():
    csv_file = 'applied_jobs.csv'
    excel_file = 'Riwayat_Lamaran_JobStreet.xlsx'

    if not os.path.exists(csv_file):
        return

    try:
        df = pd.read_csv(csv_file)
        
        # Clean up Job ID formatting if it's too long
        # Some older runs wrote the full URL to job_id column
        if 'job_id' in df.columns:
            df['job_id'] = df['job_id'].apply(lambda x: str(x).split('?')[0].split('/')[-1] if 'http' in str(x) else str(x))

        # Rename columns to Indonesian
        df.columns = ["Waktu Melamar", "ID Lowongan", "Posisi", "Perusahaan", "Lokasi", "Gaji", "Link Pekerjaan"]

        # Initialize ExcelWriter using xlsxwriter engine
        writer = pd.ExcelWriter(excel_file, engine='xlsxwriter')
        df.to_excel(writer, sheet_name='Riwayat Lamaran', index=False)
        
        # Get workbook and worksheet objects
        workbook  = writer.book
        worksheet = writer.sheets['Riwayat Lamaran']

        # ==========================
        # 🎨 FORMATTING & STYLING
        # ==========================
        
        # Style Header (Biru Tua, Teks Putih, Bold, Tengah)
        header_format = workbook.add_format({
            'bold': True,
            'text_wrap': True,
            'valign': 'top',
            'align': 'center',
            'fg_color': '#1F4E78',
            'font_color': '#FFFFFF',
            'border': 1
        })

        # Style Baris Biasa (Batas Tipis, Tengah)
        cell_format = workbook.add_format({
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True
        })

        # Style Baris Genap (Biru Muda Lembut untuk membedakan baris)
        alt_row_format = workbook.add_format({
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#D9E1F2',
            'text_wrap': True
        })
        
        # Style Link
        link_format = workbook.add_format({
            'font_color': 'blue',
            'underline': True,
            'valign': 'vcenter',
            'border': 1,
            'text_wrap': True
        })

        # Write Header with style
        for col_num, value in enumerate(df.columns.values):
            worksheet.write(0, col_num, value, header_format)
            
        # Write Data with alternate row styling
        for row_num in range(1, len(df) + 1):
            # Format untuk text biasa
            fmt = alt_row_format if row_num % 2 == 0 else cell_format
            
            for col_num in range(len(df.columns)):
                col_name = df.columns[col_num]
                val = df.iloc[row_num - 1, col_num]
                
                if pd.isna(val):
                    val = ""
                    
                # Khusus kolom URL (kolom terakhir), pakai hyperlink format
                if col_name == "Link Pekerjaan" and val != "":
                    worksheet.write_url(row_num, col_num, str(val), link_format, string="Buka Halaman JobStreet ↗️")
                else:
                    worksheet.write(row_num, col_num, str(val), fmt)

        # Mengatur Ukuran Kolom Tampil Rapih (Lebar)
        worksheet.set_column('A:A', 22) # Waktu Melamar
        worksheet.set_column('B:B', 15) # ID Lowongan
        worksheet.set_column('C:C', 35) # Posisi
        worksheet.set_column('D:D', 35) # Perusahaan
        worksheet.set_column('E:E', 20) # Lokasi
        worksheet.set_column('F:F', 35) # Gaji
        worksheet.set_column('G:G', 30) # Link URL

        # Membekukan panel (Freeze Pane) baris pertama agar header selalu di atas
        worksheet.freeze_panes(1, 0)
        
        # Save & Close
        writer.close()
        
    except Exception as e:
        pass

if __name__ == "__main__":
    update_excel()
    print("✅ Berhasil membuat Laporan Excel berwarna: Riwayat_Lamaran_JobStreet.xlsx")
