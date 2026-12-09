from services.traffic_service import TrafficSystem

def main():
    system = TrafficSystem()
    while True:
        print("\n" + "=" * 56)
        print("   SMART TRAFFIC LIGHT SIMULATION (PYTHON CLI - K03)")
        print("=" * 56)
        print("1. Muat Data Simulasi Contoh")
        print("2. Tambah Persimpangan Baru (Array List & Graph)")
        print("3. Tambah Kendaraan ke Antrean (Dictionary & Queue)")
        print("4. Tampilkan Kondisi Antrean Tiap Jalur")
        print("5. Ubah Fase Lampu Lalu Lintas (Stack)")
        print("6. Undo Perubahan Fase Lampu Terakhir (Stack Pop)")
        print("7. Jalankan 1 Siklus Simulasi (Dequeue & Linked List)")
        print("8. Lihat Riwayat Kendaraan Melintas (Single Linked List)")
        print("9. Kelola & Lihat Jaringan Jalan (Graph & BFS)")
        print("10. Cari Kendaraan berdasarkan ID (Dictionary)")
        print("0. Keluar")
        print("=" * 56)

        choice = input("Pilih menu [0-10]: ").strip()

        if choice == "1":
            _, msg = system.load_sample_data()
            print(msg)
        elif choice == "2":
            iid = input("ID Persimpangan (misal SP3): ")
            name = input("Nama Persimpangan: ")
            lanes = input("Daftar Jalur (pisahkan koma, 2-4 jalur): ").split(",")
            _, msg = system.add_intersection(iid, name, lanes)
            print(msg)
        elif choice == "3":
            vid = input("ID Kendaraan (misal K-06 / AMB-02): ")
            vtype = input("Jenis (Mobil/Motor/Bus/Truk/Ambulans/Pemadam/Polisi): ")
            iid = input("ID Persimpangan: ")
            lane = input("Jalur Asal: ")
            _, msg = system.add_vehicle(vid, vtype, iid, lane)
            print(msg)
        elif choice == "4":
            print("\n" + system.show_queues())
        elif choice == "5":
            iid = input("ID Persimpangan: ")
            lane = input("Nama Jalur: ")
            phase = input("Fase Baru (MERAH/KUNING/HIJAU): ")
            _, msg = system.controller.set_phase(iid, lane, phase)
            print(msg)
        elif choice == "6":
            _, msg = system.controller.undo_last_phase()
            print(msg)
        elif choice == "7":
            iid = input("ID Persimpangan yang diproses: ")
            cap_raw = input("Kapasitas kendaraan per siklus [default 2]: ").strip()
            cap = int(cap_raw) if cap_raw.isdigit() else 2
            _, msg, _ = system.controller.process_cycle(iid, cap)
            print(msg)
        elif choice == "8":
            print("\n--- RIWAYAT KENDARAAN MELINTAS ---")
            print(system.history_list.display_history())
        elif choice == "9":
            print("\n1. Tampilkan Jaringan Graph")
            print("2. Tambah Jalan Penghubung (Edge)")
            print("3. Cari Rute Terpendek (BFS)")
            sub = input("Pilih submenu [1-3]: ").strip()
            if sub == "1":
                print("\n" + system.road_graph.display_network())
            elif sub == "2":
                s = input("Dari Persimpangan: ")
                d = input("Ke Persimpangan: ")
                r = input("Nama Jalan: ")
                _, msg = system.road_graph.add_road(s, d, r)
                print(msg)
            elif sub == "3":
                s = input("Simpang Asal: ")
                t = input("Simpang Tujuan: ")
                path = system.road_graph.bfs_shortest_path(s, t)
                print(f"Rute BFS: {' -> '.join(path)}" if path else "Rute tidak ditemukan.")
        elif choice == "10":
            vid = input("Masukkan ID Kendaraan: ")
            v = system.find_vehicle(vid)
            print(f"Ditemukan: {v.to_dict()}" if v else "Kendaraan tidak ditemukan.")
        elif choice == "0":
            print("Terima kasih! Simulasi selesai.")
            break
        else:
            print("Pilihan tidak valid, silakan masukkan angka 0-10.")

if __name__ == "__main__":
    main()