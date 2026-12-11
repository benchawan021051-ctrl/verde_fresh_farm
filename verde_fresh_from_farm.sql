-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Dec 11, 2026 at 04:16 AM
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
-- Database: `verde_fresh_from_farm`
--

-- --------------------------------------------------------

--
-- Table structure for table `admins`
--

CREATE TABLE `admins` (
  `id` int(11) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `admins`
--

INSERT INTO `admins` (`id`, `username`, `password_hash`, `created_at`) VALUES
(1, 'GM', 'scrypt:32768:8:1$8ktFzShiqTMtsYKA$ef099a2e52c8b0c9ca0e251ad36fdce5ef3c3cf0a41dba35737758a376199e5af2b993758839e828959a6a06541e7159f02d687c163136adea4038d1ecb7f761', '2026-12-06 03:52:09');

-- --------------------------------------------------------

--
-- Table structure for table `customers`
--

CREATE TABLE `customers` (
  `id` int(11) NOT NULL,
  `full_name` varchar(150) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `address` text NOT NULL,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `customers`
--

INSERT INTO `customers` (`id`, `full_name`, `phone`, `address`, `username`, `password_hash`, `created_at`) VALUES
(1, 'กุลนัดดา เทศ', '0613596280', '5/5 ม.5 จังหวัด บ่บอก เดะรู้', 'บาสแอนเนย', 'scrypt:32768:8:1$23Kgydkna8s25tb9$ca80b5fdf2c1c949c68fb0ea116ae317e3ef510b339ac9ca239a0c478b3b50ed77217652f7faa1b2b30a41e94d9db68ba1588e5aa303361b453f941b3c254fd1', '2026-12-09 03:50:45');

-- --------------------------------------------------------

--
-- Table structure for table `orders`
--

CREATE TABLE `orders` (
  `id` int(11) NOT NULL,
  `product_id` int(11) NOT NULL,
  `product_name` varchar(150) NOT NULL,
  `quantity_kg` decimal(10,2) NOT NULL,
  `price_per_kg` decimal(10,2) NOT NULL,
  `total_amount` decimal(10,2) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `order_code` varchar(30) DEFAULT NULL,
  `customer_name` varchar(150) DEFAULT NULL,
  `customer_phone` varchar(20) DEFAULT NULL,
  `customer_address` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `orders`
--

INSERT INTO `orders` (`id`, `product_id`, `product_name`, `quantity_kg`, `price_per_kg`, `total_amount`, `created_at`, `order_code`, `customer_name`, `customer_phone`, `customer_address`) VALUES
(1, 3, 'ผักสลัดกรีนโอ๊ค', 2.00, 45.00, 90.00, '2026-12-03 02:58:33', NULL, NULL, NULL, NULL),
(2, 2, 'คะน้าฮ่องกง', 5.00, 30.00, 150.00, '2026-12-03 02:59:03', NULL, NULL, NULL, NULL),
(3, 3, 'ผักสลัดกรีนโอ๊ค', 2.00, 45.00, 90.00, '2026-12-03 02:59:29', NULL, NULL, NULL, NULL),
(4, 3, 'ผักสลัดกรีนโอ๊ค', 26.00, 45.00, 1170.00, '2026-12-03 03:01:19', NULL, NULL, NULL, NULL),
(5, 1, 'ผักกาดขาว', 2.00, 25.00, 50.00, '2026-12-04 03:04:52', NULL, NULL, NULL, NULL),
(6, 2, 'คะน้าฮ่องกง', 35.00, 30.00, 1050.00, '2026-12-06 03:29:53', 'VD20261206422F93', 'คนสวย', '0645268756', '5/10'),
(7, 3, 'ผักสลัดกรีนโอ๊ค', 10.00, 45.00, 450.00, '2026-12-06 04:37:51', 'VD202612060D6A81', 'ปีศาจ ดา', '0645268756', '10/1 5'),
(8, 5, 'ผักบุ้งจีน', 5.00, 15.00, 75.00, '2026-12-06 04:48:43', 'VD20261206CC96BE', 'ปีศาจ ดา', '0645268756', '10/1'),
(9, 1, 'ผักกาดขาว', 5.00, 25.00, 125.00, '2026-12-06 04:54:53', 'VD20261206A35B88', 'ปีศาจ ดาดา', '0645268756', '10/1'),
(10, 1, 'ผักกาดขาว', 2.00, 25.00, 50.00, '2026-12-06 06:55:35', 'VD202612067E6778', 'ปีศาจ เนย', '0645268756', '5/5'),
(11, 3, 'ผักสลัดกรีนโอ๊ค', 5.00, 45.00, 225.00, '2026-12-09 03:51:31', 'VD2026120926CB8C', 'กุลนัดดา เทศ', '0613596280', '5/5 ม.5 จังหวัด บ่บอก เดะรู้'),
(12, 1, 'ผักกาดขาว', 5.00, 25.00, 125.00, '2026-12-09 04:16:08', 'VD202612091358AF', 'กุลนัดดา เทศ', '0613596280', '5/5 ม.5 จังหวัด บ่บอก เดะรู้');

-- --------------------------------------------------------

--
-- Table structure for table `products`
--

CREATE TABLE `products` (
  `id` int(11) NOT NULL,
  `farm_name` varchar(150) NOT NULL,
  `farm_location` varchar(100) NOT NULL,
  `name` varchar(150) NOT NULL,
  `price_per_kg` decimal(10,2) NOT NULL,
  `stock_kg` decimal(10,2) NOT NULL DEFAULT 0.00,
  `image` varchar(255) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `products`
--

INSERT INTO `products` (`id`, `farm_name`, `farm_location`, `name`, `price_per_kg`, `stock_kg`, `image`) VALUES
(1, 'สวนลุงสมชาย', 'เชียงใหม่', 'ผักกาดขาว', 25.00, 48.00, '7f6bdddbf6884aa3bcf606e111ce0a8e.jpg'),
(2, 'ไร่ป้าศรี', 'นครปฐม', 'คะน้าฮ่องกง', 30.00, 0.00, 'af1c5f83cbdd4ad6a01bf89fdd017385.jpg'),
(3, 'ฟาร์มออร์แกนิก', 'ราชบุรี', 'ผักสลัดกรีนโอ๊ค', 45.00, 5.00, 'f7816fe2c17d49ce9db500b4f6e3ea3a.jpg'),
(4, 'สวนเกษตรพอเพียง', 'เพชรบูรณ์', 'กะหล่ำปลี', 20.00, 60.00, 'be6b0a3deb29482c83f3f8cfed70d4db.jpg'),
(5, 'วิสาหกิจชุมชน', 'สิงห์บุรี', 'ผักบุ้งจีน', 15.00, 75.00, '923170d065224caabbd4af1c0c703525.jpg'),
(6, 'ไร่ป้าศรี', 'นครปฐม', 'แครอท', 50.00, 20.00, '1bd6598cf89d41e087b05ed689155fba.jpg');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `admins`
--
ALTER TABLE `admins`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`);

--
-- Indexes for table `customers`
--
ALTER TABLE `customers`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`);

--
-- Indexes for table `orders`
--
ALTER TABLE `orders`
  ADD PRIMARY KEY (`id`),
  ADD KEY `product_id` (`product_id`),
  ADD KEY `idx_order_code` (`order_code`);

--
-- Indexes for table `products`
--
ALTER TABLE `products`
  ADD PRIMARY KEY (`id`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `admins`
--
ALTER TABLE `admins`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `customers`
--
ALTER TABLE `customers`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `orders`
--
ALTER TABLE `orders`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=13;

--
-- AUTO_INCREMENT for table `products`
--
ALTER TABLE `products`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `orders`
--
ALTER TABLE `orders`
  ADD CONSTRAINT `orders_ibfk_1` FOREIGN KEY (`product_id`) REFERENCES `products` (`id`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
