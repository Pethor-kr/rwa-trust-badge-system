// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title RwaBadgeRegistry
 * @dev RWA信任徽章注册和验证系统
 */
contract RwaBadgeRegistry {
    
    struct Badge {
        string badgeType;
        bytes32 badgeHash;
        uint256 timestamp;
        bool isValid;
    }
    
    address public owner;
    mapping(address => Badge[]) private badges;
    mapping(bytes32 => bool) private badgeExists;
    mapping(address => bool) private hasBadges;
    
    uint256 public totalBadges;
    uint256 public totalBadgeHolders;
    
    string[] public supportedBadgeTypes;
    mapping(string => bool) private isSupportedType;
    
    event BadgeRegistered(
        address indexed owner,
        string badgeType,
        bytes32 indexed badgeHash,
        uint256 timestamp
    );
    
    event BadgeRevoked(
        address indexed owner,
        bytes32 indexed badgeHash,
        uint256 timestamp
    );
    
    event BadgeTypeAdded(string badgeType);
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }
    
    modifier validBadgeType(string memory badgeType) {
        require(isSupportedType[badgeType], "Unsupported badge type");
        _;
    }
    
    constructor() {
        owner = msg.sender;
        _addBadgeType("High-Value Badge");
        _addBadgeType("Stable Holder Badge");
        _addBadgeType("Active Market Badge");
    }
    
    function _addBadgeType(string memory badgeType) internal {
        if (!isSupportedType[badgeType]) {
            supportedBadgeTypes.push(badgeType);
            isSupportedType[badgeType] = true;
            emit BadgeTypeAdded(badgeType);
        }
    }
    
    function registerBadge(
        address badgeOwner,
        string memory badgeType,
        bytes32 badgeHash
    ) 
        public 
        onlyOwner 
        validBadgeType(badgeType)
    {
        require(badgeOwner != address(0), "Invalid badge owner address");
        require(badgeHash != bytes32(0), "Invalid badge hash");
        require(!badgeExists[badgeHash], "Badge already registered");
        
        if (!hasBadges[badgeOwner]) {
            hasBadges[badgeOwner] = true;
            totalBadgeHolders++;
        }
        
        Badge memory newBadge = Badge({
            badgeType: badgeType,
            badgeHash: badgeHash,
            timestamp: block.timestamp,
            isValid: true
        });
        
        badges[badgeOwner].push(newBadge);
        badgeExists[badgeHash] = true;
        totalBadges++;
        
        emit BadgeRegistered(badgeOwner, badgeType, badgeHash, block.timestamp);
    }
    
    function registerBadgeBatch(
        address[] memory badgeOwners,
        string[] memory badgeTypes,
        bytes32[] memory badgeHashes
    ) 
        public 
        onlyOwner 
    {
        require(
            badgeOwners.length == badgeTypes.length && 
            badgeOwners.length == badgeHashes.length,
            "Array lengths must match"
        );
        require(badgeOwners.length > 0, "Arrays cannot be empty");
        
        for (uint256 i = 0; i < badgeOwners.length; i++) {
            registerBadge(badgeOwners[i], badgeTypes[i], badgeHashes[i]);
        }
    }
    
    function verifyBadge(address badgeOwner, bytes32 badgeHash) 
        public 
        view 
        returns (bool) 
    {
        if (!badgeExists[badgeHash]) {
            return false;
        }
        
        Badge[] memory ownerBadges = badges[badgeOwner];
        for (uint256 i = 0; i < ownerBadges.length; i++) {
            if (ownerBadges[i].badgeHash == badgeHash && ownerBadges[i].isValid) {
                return true;
            }
        }
        
        return false;
    }
    
    function getBadgesByOwner(address badgeOwner) 
        public 
        view 
        returns (Badge[] memory) 
    {
        return badges[badgeOwner];
    }
    
    function getBadgeCountByOwner(address badgeOwner) 
        public 
        view 
        returns (uint256) 
    {
        Badge[] memory ownerBadges = badges[badgeOwner];
        uint256 count = 0;
        
        for (uint256 i = 0; i < ownerBadges.length; i++) {
            if (ownerBadges[i].isValid) {
                count++;
            }
        }
        
        return count;
    }
    
    function revokeBadge(address badgeOwner, bytes32 badgeHash) 
        public 
        onlyOwner 
    {
        Badge[] storage ownerBadges = badges[badgeOwner];
        bool found = false;
        
        for (uint256 i = 0; i < ownerBadges.length; i++) {
            if (ownerBadges[i].badgeHash == badgeHash && ownerBadges[i].isValid) {
                ownerBadges[i].isValid = false;
                found = true;
                emit BadgeRevoked(badgeOwner, badgeHash, block.timestamp);
                break;
            }
        }
        
        require(found, "Badge not found or already revoked");
    }
    
    function getSupportedBadgeTypes() 
        public 
        view 
        returns (string[] memory) 
    {
        return supportedBadgeTypes;
    }
    
    function isBadgeTypeSupported(string memory badgeType) 
        public 
        view 
        returns (bool) 
    {
        return isSupportedType[badgeType];
    }
    
    function getSystemStats() 
        public 
        view 
        returns (
            uint256 _totalBadges,
            uint256 _totalHolders,
            uint256 _supportedTypes
        ) 
    {
        return (totalBadges, totalBadgeHolders, supportedBadgeTypes.length);
    }
    
    function addBadgeType(string memory badgeType) 
        public 
        onlyOwner 
    {
        require(bytes(badgeType).length > 0, "Badge type cannot be empty");
        require(!isSupportedType[badgeType], "Badge type already exists");
        
        _addBadgeType(badgeType);
    }
    
    function transferOwnership(address newOwner) 
        public 
        onlyOwner 
    {
        require(newOwner != address(0), "New owner cannot be zero address");
        owner = newOwner;
    }
}