-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Dec 17, 2026 at 03:49 PM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `mrdiy_db`
--

-- --------------------------------------------------------

--
-- Table structure for table `barang`
--

CREATE TABLE `barang` (
  `id` int(11) NOT NULL,
  `kode_barang` varchar(20) NOT NULL,
  `nama_barang` varchar(120) NOT NULL,
  `kategori` varchar(50) NOT NULL,
  `harga_beli` int(11) NOT NULL,
  `harga_jual` int(11) NOT NULL,
  `stok` int(11) NOT NULL DEFAULT 0,
  `stok_minimum` int(11) NOT NULL DEFAULT 10
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `barang`
--

INSERT INTO `barang` (`id`, `kode_barang`, `nama_barang`, `kategori`, `harga_beli`, `harga_jual`, `stok`, `stok_minimum`) VALUES
(10025, 'DIY-001', 'Tumbler Stainless Vacuum 500ml', 'Peralatan Minum & Makan', 28000, 49000, 35, 10),
(10026, 'DIY-002', 'Boneka Beruang Plush Lembut 30cm', 'Gaya Hidup & Boneka', 32000, 59000, 18, 5),
(10027, 'DIY-003', 'Sandal Rumah Empuk Anti Slip Size 40', 'Gaya Hidup & Boneka', 18000, 35000, 25, 8),
(10028, 'DIY-004', 'Pulpen Gel Hitam 0.5mm (Satuan)', 'Alat Tulis & Kantor', 1500, 3500, 17000, 30),
(10029, 'DIY-005', 'Baterai Alkaline AA Isi 4', 'Perkakas & Otomotif', 8000, 15000, 8, 15),
(10030, 'DIY-006', 'Kabel Ties Putih 20cm (Pack 100)', 'Perkakas & Otomotif', 6500, 12000, 40, 10),
(10031, 'DIY-007', 'Lampu Tidur LED Karakter Awan', 'Dekorasi & Aksesoris', 14000, 27000, 6, 10),
(10032, 'DIY-008', 'Botol Minum Motivasi 1 Liter', 'Peralatan Minum & Makan', 19000, 38000, 22, 8),
(10033, 'DIY-009', 'Obeng Set Presisi 24 in 1', 'Perkakas & Otomotif', 21000, 39000, 14, 5),
(10034, 'DIY-010', 'Buku Catatan Spiral A5 Kraft', 'Alat Tulis & Kantor', 7000, 14000, 50, 15);

-- --------------------------------------------------------

--
-- Table structure for table `log_aktivitas`
--

CREATE TABLE `log_aktivitas` (
  `id` int(11) NOT NULL,
  `aksi` varchar(50) NOT NULL,
  `status` enum('BERHASIL','DITOLAK','GAGAL') NOT NULL,
  `detail` text DEFAULT NULL,
  `waktu` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `log_aktivitas`
--

INSERT INTO `log_aktivitas` (`id`, `aksi`, `status`, `detail`, `waktu`) VALUES
(1, 'IMPORT_CSV', 'BERHASIL', 'Berhasil impor 10 baris dari CSV', '2026-12-15 04:16:05'),
(2, 'VALIDASI_INPUT', 'DITOLAK', 'Format Kode Barang wajib DIY-XXX (contoh: DIY-001 atau DIY-0001).', '2026-12-15 04:16:57'),
(3, 'TAMBAH_BARANG', 'BERHASIL', 'Menambah DIY-9991 - Tumbler Uji Coba', '2026-12-15 04:17:49'),
(4, 'TRANSAKSI_KELUAR', 'BERHASIL', 'DIY-9991 (4 pcs) - Uji PyTest', '2026-12-15 04:17:49'),
(5, 'PENJUALAN', 'DITOLAK', 'Stok DIY-9991 tidak cukup (sisa 6, minta 100)', '2026-12-15 04:17:49'),
(6, 'TRANSAKSI_MASUK', 'BERHASIL', 'DIY-9991 (5000 pcs) - Uji Restock 5000', '2026-12-15 04:17:49'),
(7, 'TAMBAH_BARANG', 'BERHASIL', 'Menambah DIY-9991 - Tumbler Uji Coba', '2026-12-15 05:52:07'),
(8, 'TRANSAKSI_KELUAR', 'BERHASIL', 'DIY-9991 (4 pcs) - Uji PyTest', '2026-12-15 05:52:07'),
(9, 'PENJUALAN', 'DITOLAK', 'Stok DIY-9991 tidak cukup (sisa 6, minta 100)', '2026-12-15 05:52:07'),
(10, 'TRANSAKSI_MASUK', 'BERHASIL', 'DIY-9991 (5000 pcs) - Uji Restock 5000', '2026-12-15 05:52:07'),
(11, 'VALIDASI_INPUT', 'DITOLAK', 'Format Kode Barang wajib DIY-XXX (contoh: DIY-001 atau DIY-0001).', '2026-12-15 05:52:31'),
(12, 'VALIDASI_INPUT', 'DITOLAK', 'Harga, stok, dan stok minimum wajib berupa angka bulat.', '2026-12-16 03:59:58'),
(13, 'TAMBAH_BARANG', 'BERHASIL', 'Menambah DIY-011 - Bohlamp Philips TForce', '2026-12-16 04:00:08'),
(14, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:00:24'),
(15, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:00:33'),
(16, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:00:48'),
(17, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:01:46'),
(18, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-011', '2026-12-16 04:01:57'),
(19, 'TAMBAH_BARANG', 'BERHASIL', 'Menambah DIY-011 - Bohlamp Philips TForce', '2026-12-16 04:02:33'),
(20, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:03:24'),
(21, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:04:27'),
(22, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:06:13'),
(23, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:06:24'),
(24, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:07:52'),
(25, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:08:35'),
(26, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-011', '2026-12-16 04:08:51'),
(27, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-010', '2026-12-16 07:19:50'),
(28, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-011', '2026-12-16 11:08:58'),
(29, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-009', '2026-12-16 11:49:02'),
(30, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-008', '2026-12-16 11:49:11'),
(31, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-007', '2026-12-16 11:49:28'),
(32, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-006', '2026-12-16 11:49:34'),
(33, 'HAPUS_MASSAL', 'BERHASIL', 'Menghapus 5 barang sekaligus', '2026-12-16 12:09:57'),
(34, 'IMPORT_CSV', 'BERHASIL', 'Berhasil impor 10 baris dari CSV', '2026-12-16 12:10:05'),
(35, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-010', '2026-12-16 12:10:17'),
(36, 'HAPUS_BARANG', 'BERHASIL', 'Menghapus barang DIY-001', '2026-12-16 12:10:21'),
(37, 'HAPUS_MASSAL', 'BERHASIL', 'Menghapus 8 barang sekaligus', '2026-12-16 12:10:28'),
(38, 'IMPORT_CSV', 'BERHASIL', 'Berhasil impor 10 baris dari CSV', '2026-12-16 12:11:49'),
(39, 'UBAH_BARANG', 'BERHASIL', 'Memperbarui info DIY-004', '2026-12-17 14:13:16'),
(40, 'TRANSAKSI_KELUAR', 'BERHASIL', 'DIY-004 (1000 pcs) - dibeli ceo', '2026-12-17 14:14:10'),
(41, 'TRANSAKSI_MASUK', 'BERHASIL', 'DIY-004 (1000 pcs) - ditraktir piji', '2026-12-17 14:14:39'),
(42, 'TRANSAKSI_MASUK', 'BERHASIL', 'DIY-004 (5000 pcs) - Restock Instan 1 Karton Besar (+5.000 pcs)', '2026-12-17 14:15:23');

-- --------------------------------------------------------

--
-- Table structure for table `riwayat_transaksi`
--

CREATE TABLE `riwayat_transaksi` (
  `id` int(11) NOT NULL,
  `kode_barang` varchar(20) NOT NULL,
  `nama_barang` varchar(120) NOT NULL,
  `jenis_transaksi` enum('MASUK','KELUAR') NOT NULL,
  `jumlah` int(11) NOT NULL,
  `total_nilai` bigint(20) NOT NULL,
  `keterangan` varchar(200) DEFAULT NULL,
  `waktu` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `riwayat_transaksi`
--

INSERT INTO `riwayat_transaksi` (`id`, `kode_barang`, `nama_barang`, `jenis_transaksi`, `jumlah`, `total_nilai`, `keterangan`, `waktu`) VALUES
(1, 'DIY-9991', 'Tumbler Uji Coba', 'KELUAR', 4, 140000, 'Uji PyTest', '2026-12-15 04:17:49'),
(2, 'DIY-9991', 'Tumbler Uji Coba', 'MASUK', 5000, 100000000, 'Uji Restock 5000', '2026-12-15 04:17:49'),
(3, 'DIY-9991', 'Tumbler Uji Coba', 'KELUAR', 4, 140000, 'Uji PyTest', '2026-12-15 05:52:07'),
(4, 'DIY-9991', 'Tumbler Uji Coba', 'MASUK', 5000, 100000000, 'Uji Restock 5000', '2026-12-15 05:52:07'),
(5, 'DIY-004', 'Pulpen Gel Hitam 0.5mm (Satuan)', 'KELUAR', 1000, 3500000, 'dibeli ceo', '2026-12-17 14:14:10'),
(6, 'DIY-004', 'Pulpen Gel Hitam 0.5mm (Satuan)', 'MASUK', 1000, 1500000, 'ditraktir piji', '2026-12-17 14:14:39'),
(7, 'DIY-004', 'Pulpen Gel Hitam 0.5mm (Satuan)', 'MASUK', 5000, 7500000, 'Restock Instan 1 Karton Besar (+5.000 pcs)', '2026-12-17 14:15:23');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `barang`
--
ALTER TABLE `barang`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `kode_barang` (`kode_barang`),
  ADD KEY `idx_nama` (`nama_barang`),
  ADD KEY `idx_kategori` (`kategori`);

--
-- Indexes for table `log_aktivitas`
--
ALTER TABLE `log_aktivitas`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `riwayat_transaksi`
--
ALTER TABLE `riwayat_transaksi`
  ADD PRIMARY KEY (`id`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `barang`
--
ALTER TABLE `barang`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=10035;

--
-- AUTO_INCREMENT for table `log_aktivitas`
--
ALTER TABLE `log_aktivitas`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=43;

--
-- AUTO_INCREMENT for table `riwayat_transaksi`
--
ALTER TABLE `riwayat_transaksi`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=8;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
