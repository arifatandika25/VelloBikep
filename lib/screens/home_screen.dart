import 'package:flutter/material.dart';

import '../services/auth_service.dart';
import '../services/bike_service.dart';
import 'hubungkan_gps_screen.dart';
import 'sewa_sepeda_screen.dart';
import '../widgets/fleet_map.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.user, this.bikeService});

  final AuthUser user;
  final BikeService? bikeService;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late final BikeService _bikeService = widget.bikeService ?? ApiBikeService();
  List<Bike> _bikes = [];
  bool _isLoading = true;
  String? _loadError;

  @override
  void initState() {
    super.initState();
    _loadBikes();
  }

  Future<void> _loadBikes() async {
    setState(() => _isLoading = true);
    try {
      final bikes = await _bikeService.getBikes();
      if (mounted) {
        setState(() {
          _bikes = bikes;
          _loadError = null;
        });
      }
    } on BikeApiException catch (error) {
      if (mounted) setState(() => _loadError = error.message);
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  Future<void> _openRental() async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => SewaSepedaScreen(bikeService: _bikeService),
      ),
    );
    if (mounted) _loadBikes();
  }

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(24.0),
        children: [
          Row(
            children: [
              const CircleAvatar(
                radius: 24,
                backgroundColor: Color(0xFFE0F2F1),
                child: Icon(Icons.person, color: Color(0xFF2F9C89)),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Hello, ${widget.user.fullName}',
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 6,
                ),
                decoration: BoxDecoration(
                  color: const Color(0xFFE0F2F1),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: const Text(
                  'Online',
                  style: TextStyle(
                    color: Color(0xFF2F9C89),
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 24),
          Row(
            children: [
              _buildStatCard(_statValue(_bikes.length), 'Total Sepeda'),
              const SizedBox(width: 8),
              _buildStatCard(
                _statValue(
                  _bikes
                      .where((bike) => bike.status == BikeStatus.available)
                      .length,
                ),
                'Available',
                color: const Color(0xFF2F9C89),
              ),
              const SizedBox(width: 8),
              _buildStatCard(
                _statValue(
                  _bikes
                      .where((bike) => bike.status == BikeStatus.rented)
                      .length,
                ),
                'Rented',
                color: Colors.red,
              ),
            ],
          ),
          if (_loadError != null) ...[
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: Text(
                    _loadError!,
                    style: const TextStyle(color: Colors.red, fontSize: 12),
                  ),
                ),
                TextButton(
                  onPressed: _loadBikes,
                  child: const Text('Coba lagi'),
                ),
              ],
            ),
          ] else if (_isLoading && _bikes.isEmpty) ...[
            const SizedBox(height: 8),
            const LinearProgressIndicator(),
          ],
          const SizedBox(height: 24),
          Row(
            children: [
              Expanded(
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF2F9C89),
                  ),
                  onPressed: _openRental,
                  child: const Text(
                    '+ Sewa Sepeda',
                    style: TextStyle(color: Colors.white),
                  ),
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: OutlinedButton(
                  style: OutlinedButton.styleFrom(
                    side: const BorderSide(color: Color(0xFF2F9C89)),
                  ),
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) => const HubungkanGPSScreen(),
                      ),
                    );
                  },
                  child: const Text(
                    '+ Tambah Kode GPS',
                    style: TextStyle(color: Color(0xFF2F9C89)),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 24),
          const Text(
            'Live Fleet Monitoring',
            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
          ),
          const SizedBox(height: 12),
          Container(
            height: 260,
            decoration: BoxDecoration(
              color: Colors.grey[200],
              borderRadius: BorderRadius.circular(16),
            ),
            child: const FleetMap(),
          ),
          const SizedBox(height: 8),
          const Text(
            'Lokasi peta diperbarui dari alat GPS setelah mendapatkan sinyal.',
            style: TextStyle(color: Colors.grey, fontSize: 12),
          ),
        ],
      ),
    );
  }

  String _statValue(int value) => _isLoading && _bikes.isEmpty ? '…' : '$value';

  Widget _buildStatCard(
    String value,
    String label, {
    Color color = Colors.black,
  }) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          border: Border.all(color: Colors.grey.shade300),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              value,
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: color,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              label,
              style: const TextStyle(fontSize: 12, color: Colors.grey),
            ),
          ],
        ),
      ),
    );
  }
}
